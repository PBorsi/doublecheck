from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session, aliased
from app.modules.audit import service as auditoria
from app.modules.files.models import StoredFile
from app.modules.products.models import ProductModule, TestCategory
from app.modules.products.service import NaoEncontrado, obter_produto
from app.modules.test_library.models import TestCase, TestCaseVersion, TestCaseVersionFile
from app.modules.test_library.schemas import TesteIn

_CAMPOS_CONTEUDO = (
    "name", "description", "objective", "preconditions", "steps",
    "expected_result", "expected_evidence", "criticality", "est_minutes",
)


class DadoInvalido(Exception):
    pass


# ---------- Leitura ----------


def _arquivos_da_versao(db: Session, version_id: int) -> list[dict]:
    linhas = db.execute(
        select(TestCaseVersionFile.file_id, TestCaseVersionFile.role, StoredFile.filename, StoredFile.size)
        .join(StoredFile, StoredFile.id == TestCaseVersionFile.file_id)
        .where(TestCaseVersionFile.version_id == version_id)
        .order_by(StoredFile.filename)
    ).all()
    return [
        {"file_id": f, "role": r, "filename": n, "size": s} for f, r, n, s in linhas
    ]


def _versao_dict(db: Session, versao: TestCaseVersion) -> dict:
    dados = {c: getattr(versao, c) for c in _CAMPOS_CONTEUDO}
    dados.update(
        version_no=versao.version_no,
        change_note=versao.change_note,
        created_by=versao.created_by,
        created_at=versao.created_at,
        files=_arquivos_da_versao(db, versao.id),
    )
    return dados


def _obter_caso(db: Session, product_id: int, test_id: int) -> TestCase:
    caso = db.get(TestCase, test_id)
    # Precisa pertencer ao produto da URL.
    if caso is None or caso.product_id != product_id:
        raise NaoEncontrado("Teste não encontrado.")
    return caso


def _ultima_versao(db: Session, test_id: int) -> TestCaseVersion:
    return db.scalars(
        select(TestCaseVersion)
        .where(TestCaseVersion.test_case_id == test_id)
        .order_by(TestCaseVersion.version_no.desc())
        .limit(1)
    ).one()


def _montar(db: Session, caso: TestCase, versao: TestCaseVersion) -> dict:
    return {
        "id": caso.id,
        "product_id": caso.product_id,
        "module_id": caso.module_id,
        "category_id": caso.category_id,
        "execution_type": caso.execution_type,
        "kind": caso.kind,
        "active": caso.active,
        "version": _versao_dict(db, versao),
    }


def obter_teste(db: Session, product_id: int, test_id: int) -> dict:
    obter_produto(db, product_id)
    caso = _obter_caso(db, product_id, test_id)
    return _montar(db, caso, _ultima_versao(db, caso.id))


def listar_testes(
    db: Session,
    product_id: int,
    *,
    module_id: int | None = None,
    category_id: int | None = None,
    criticality: str | None = None,
    busca: str | None = None,
    incluir_inativos: bool = False,
    kind: str | None = "padrao",
) -> list[dict]:
    obter_produto(db, product_id)
    v2 = aliased(TestCaseVersion)
    ultima = (
        select(func.max(v2.version_no))
        .where(v2.test_case_id == TestCase.id)
        .correlate(TestCase)
        .scalar_subquery()
    )
    consulta = (
        select(TestCase, TestCaseVersion)
        .join(
            TestCaseVersion,
            and_(
                TestCaseVersion.test_case_id == TestCase.id,
                TestCaseVersion.version_no == ultima,
            ),
        )
        .where(TestCase.product_id == product_id)
        .order_by(TestCaseVersion.name)
    )
    if not incluir_inativos:
        consulta = consulta.where(TestCase.active.is_(True))
    if kind:
        consulta = consulta.where(TestCase.kind == kind)
    if module_id is not None:
        consulta = consulta.where(TestCase.module_id == module_id)
    if category_id is not None:
        consulta = consulta.where(TestCase.category_id == category_id)
    if criticality:
        consulta = consulta.where(TestCaseVersion.criticality == criticality)
    if busca and busca.strip():
        termo = f"%{busca.strip().lower()}%"
        consulta = consulta.where(func.lower(TestCaseVersion.name).like(termo))
    return [
        {
            "id": c.id, "name": v.name, "module_id": c.module_id,
            "category_id": c.category_id, "execution_type": c.execution_type, "kind": c.kind,
            "criticality": v.criticality, "est_minutes": v.est_minutes,
            "version_no": v.version_no, "active": c.active,
        }
        for c, v in db.execute(consulta).all()
    ]


def listar_versoes(db: Session, product_id: int, test_id: int) -> list[TestCaseVersion]:
    obter_produto(db, product_id)
    _obter_caso(db, product_id, test_id)
    return list(
        db.scalars(
            select(TestCaseVersion)
            .where(TestCaseVersion.test_case_id == test_id)
            .order_by(TestCaseVersion.version_no.desc())
        )
    )


def dados_da_versao(db: Session, versao: TestCaseVersion) -> dict:
    """Conteúdo completo de uma versão, com arquivos. Usado por outros módulos."""
    return _versao_dict(db, versao)


def obter_versao(db: Session, product_id: int, test_id: int, version_no: int) -> dict:
    obter_produto(db, product_id)
    caso = _obter_caso(db, product_id, test_id)
    versao = db.scalar(
        select(TestCaseVersion).where(
            TestCaseVersion.test_case_id == caso.id,
            TestCaseVersion.version_no == version_no,
        )
    )
    if versao is None:
        raise NaoEncontrado("Versão não encontrada.")
    return _montar(db, caso, versao)


# ---------- Escrita ----------


def _validar_referencias(db: Session, product_id: int, dados: TesteIn) -> None:
    if dados.module_id is not None:
        m = db.get(ProductModule, dados.module_id)
        if m is None or m.product_id != product_id:
            raise DadoInvalido("Módulo inválido para este produto.")
    if dados.category_id is not None:
        c = db.get(TestCategory, dados.category_id)
        if c is None or c.product_id != product_id:
            raise DadoInvalido("Categoria inválida para este produto.")
    ids = [a.file_id for a in dados.files]
    if len(set(ids)) != len(ids):
        raise DadoInvalido("O mesmo arquivo foi informado mais de uma vez.")
    if ids:
        existentes = set(db.scalars(select(StoredFile.id).where(StoredFile.id.in_(ids))))
        if existentes != set(ids):
            raise DadoInvalido("Um dos arquivos informados não existe.")


def _conteudo(dados: TesteIn) -> dict:
    conteudo = dados.model_dump(include=set(_CAMPOS_CONTEUDO))
    return conteudo


def _criar_versao(
    db: Session, test_id: int, numero: int, dados: TesteIn, ator_id: int
) -> TestCaseVersion:
    versao = TestCaseVersion(
        test_case_id=test_id,
        version_no=numero,
        change_note=dados.change_note.strip(),
        created_by=ator_id,
        **_conteudo(dados),
    )
    db.add(versao)
    db.flush()
    for ref in dados.files:
        db.add(TestCaseVersionFile(version_id=versao.id, file_id=ref.file_id, role=ref.role))
    db.flush()
    return versao


def criar_teste(db: Session, product_id: int, dados: TesteIn, ator_id: int) -> dict:
    obter_produto(db, product_id)
    _validar_referencias(db, product_id, dados)
    caso = TestCase(
        product_id=product_id,
        module_id=dados.module_id,
        category_id=dados.category_id,
        execution_type=dados.execution_type,
        kind=dados.kind,
        active=dados.active,
    )
    db.add(caso)
    db.flush()
    versao = _criar_versao(db, caso.id, 1, dados, ator_id)
    auditoria.registrar(
        db, entity="test_case", entity_id=caso.id, action="criar", actor_id=ator_id,
        diff={"product_id": product_id, "name": versao.name, "version_no": 1},
    )
    db.commit()
    return _montar(db, caso, versao)


def atualizar_teste(
    db: Session, product_id: int, test_id: int, dados: TesteIn, ator_id: int
) -> dict:
    obter_produto(db, product_id)
    caso = _obter_caso(db, product_id, test_id)
    _validar_referencias(db, product_id, dados)
    atual = _ultima_versao(db, caso.id)

    # Classificação: altera o teste, sem criar versão.
    mudancas = {}
    for campo in ("module_id", "category_id", "execution_type", "kind", "active"):
        novo = getattr(dados, campo)
        antigo = getattr(caso, campo)
        if novo != antigo:
            mudancas[campo] = {"de": antigo, "para": novo}
            setattr(caso, campo, novo)

    # Conteúdo: qualquer diferença gera uma nova versão. Se nada mudou, não cria.
    novo_conteudo = _conteudo(dados)
    conteudo_atual = {c: getattr(atual, c) for c in _CAMPOS_CONTEUDO}
    arquivos_atuais = {(a["file_id"], a["role"]) for a in _arquivos_da_versao(db, atual.id)}
    arquivos_novos = {(a.file_id, a.role) for a in dados.files}
    versao = atual
    if novo_conteudo != conteudo_atual or arquivos_novos != arquivos_atuais:
        versao = _criar_versao(db, caso.id, atual.version_no + 1, dados, ator_id)
        mudancas["nova_versao"] = versao.version_no
    if mudancas:
        auditoria.registrar(
            db, entity="test_case", entity_id=caso.id, action="atualizar",
            actor_id=ator_id, diff=mudancas,
        )
        db.commit()
    return _montar(db, caso, versao)
