from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.modules.audit import service as auditoria
from app.modules.deploys.models import STATUS_DECIDIDOS, Deploy, DeployItem
from app.modules.deploys.schemas import DeployCreate, DeployUpdate
from app.modules.executions.models import Execution, estado_da_execucao
from app.modules.identity.models import User
from app.modules.products.models import Environment
from app.modules.products.service import Conflito, NaoEncontrado, obter_produto
from app.modules.test_library.models import TestCase, TestCaseVersion
from app.modules.test_library.service import DadoInvalido

_ORDEM_CRITICIDADE = {"critica": 0, "alta": 1, "media": 2, "baixa": 3}


def _obter(db: Session, deploy_id: int) -> Deploy:
    deploy = db.get(Deploy, deploy_id)
    if deploy is None:
        raise NaoEncontrado("Deploy não encontrado.")
    return deploy


def _exigir_editavel(deploy: Deploy) -> None:
    if deploy.status in STATUS_DECIDIDOS:
        raise Conflito("Este deploy já tem decisão final registrada e não pode ser alterado.")


def _validar_ambiente(db: Session, product_id: int, environment_id: int) -> None:
    ambiente = db.get(Environment, environment_id)
    if ambiente is None or ambiente.product_id != product_id:
        raise DadoInvalido("Ambiente inválido para este produto.")


def _validar_responsavel(db: Session, user_id: int) -> None:
    user = db.get(User, user_id)
    if user is None or not user.active:
        raise DadoInvalido("Responsável inválido.")


def _ultima_versao_id(db: Session, test_id: int) -> int:
    return db.scalars(
        select(TestCaseVersion.id)
        .where(TestCaseVersion.test_case_id == test_id)
        .order_by(TestCaseVersion.version_no.desc())
        .limit(1)
    ).one()


def _montar_execucao(db: Session, deploy_id: int, product_id: int, test_id: int) -> Execution:
    caso = db.get(TestCase, test_id)
    if caso is None or caso.product_id != product_id:
        raise DadoInvalido(f"Teste {test_id} não pertence a este produto.")
    if not caso.active:
        raise DadoInvalido("Teste arquivado não pode entrar em um deploy.")
    ja_existe = db.scalar(
        select(Execution.id)
        .join(TestCaseVersion, TestCaseVersion.id == Execution.test_case_version_id)
        .where(Execution.deploy_id == deploy_id, TestCaseVersion.test_case_id == test_id)
    )
    if ja_existe:
        raise Conflito("Este teste já está no checklist do deploy.")
    return Execution(
        deploy_id=deploy_id,
        test_case_version_id=_ultima_versao_id(db, test_id),
        scope=caso.kind,
    )


# ---------- Leitura ----------


def _checklist(db: Session, deploy_id: int) -> list[dict]:
    linhas = db.execute(
        select(Execution, TestCaseVersion, TestCase)
        .join(TestCaseVersion, TestCaseVersion.id == Execution.test_case_version_id)
        .join(TestCase, TestCase.id == TestCaseVersion.test_case_id)
        .where(Execution.deploy_id == deploy_id)
    ).all()
    itens = [
        {
            "execution_id": e.id, "test_case_id": c.id, "name": v.name, "kind": c.kind,
            "scope": e.scope, "criticality": v.criticality, "version_no": v.version_no,
            "module_id": c.module_id, "category_id": c.category_id, "result": e.result,
            "estado": estado_da_execucao(e.result, e.started_at),
            "executed_by": e.executed_by, "started_at": e.started_at, "finished_at": e.finished_at,
        }
        for e, v, c in linhas
    ]
    itens.sort(
        key=lambda i: (
            0 if i["scope"] == "padrao" else 1,
            _ORDEM_CRITICIDADE.get(i["criticality"], 9),
            i["name"].lower(),
        )
    )
    return itens


def _montar(db: Session, deploy: Deploy) -> dict:
    itens = db.scalars(
        select(DeployItem).where(DeployItem.deploy_id == deploy.id).order_by(DeployItem.id)
    ).all()
    return {
        "id": deploy.id, "product_id": deploy.product_id,
        "environment_id": deploy.environment_id, "version_label": deploy.version_label,
        "deployed_at": deploy.deployed_at, "responsible_id": deploy.responsible_id,
        "description": deploy.description, "status": deploy.status,
        "decided_by": deploy.decided_by, "decided_at": deploy.decided_at,
        "decision_note": deploy.decision_note, "created_at": deploy.created_at,
        "items": [{"key": i.key, "title": i.title} for i in itens],
        "checklist": _checklist(db, deploy.id),
    }


def obter_deploy(db: Session, deploy_id: int) -> dict:
    return _montar(db, _obter(db, deploy_id))


def listar_deploys(
    db: Session,
    *,
    product_id: int | None = None,
    environment_id: int | None = None,
    status: str | None = None,
    busca: str | None = None,
) -> list[dict]:
    consulta = select(Deploy).order_by(Deploy.deployed_at.desc(), Deploy.id.desc())
    if product_id is not None:
        consulta = consulta.where(Deploy.product_id == product_id)
    if environment_id is not None:
        consulta = consulta.where(Deploy.environment_id == environment_id)
    if status:
        consulta = consulta.where(Deploy.status == status)
    if busca and busca.strip():
        consulta = consulta.where(
            func.lower(Deploy.version_label).like(f"%{busca.strip().lower()}%")
        )
    deploys = list(db.scalars(consulta))
    if not deploys:
        return []
    ids = [d.id for d in deploys]
    contagens = {
        deploy_id: (total, executados or 0)
        for deploy_id, total, executados in db.execute(
            select(
                Execution.deploy_id,
                func.count(Execution.id),
                func.sum(case((Execution.result != "nao_executado", 1), else_=0)),
            )
            .where(Execution.deploy_id.in_(ids))
            .group_by(Execution.deploy_id)
        )
    }
    return [
        {
            "id": d.id, "product_id": d.product_id, "environment_id": d.environment_id,
            "version_label": d.version_label, "deployed_at": d.deployed_at,
            "responsible_id": d.responsible_id, "status": d.status,
            "total": contagens.get(d.id, (0, 0))[0],
            "executados": contagens.get(d.id, (0, 0))[1],
        }
        for d in deploys
    ]


# ---------- Escrita ----------


def criar_deploy(db: Session, dados: DeployCreate, ator_id: int) -> dict:
    obter_produto(db, dados.product_id)
    _validar_ambiente(db, dados.product_id, dados.environment_id)
    responsavel = dados.responsible_id or ator_id
    _validar_responsavel(db, responsavel)

    deploy = Deploy(
        product_id=dados.product_id,
        environment_id=dados.environment_id,
        version_label=dados.version_label,
        deployed_at=dados.deployed_at.replace(tzinfo=None),
        responsible_id=responsavel,
        description=dados.description,
        created_by=ator_id,
    )
    db.add(deploy)
    db.flush()
    for item in dados.items:
        db.add(DeployItem(deploy_id=deploy.id, key=item.key, title=item.title))
    for test_id in dict.fromkeys(dados.test_ids):  # remove repetidos, mantém a ordem
        db.add(_montar_execucao(db, deploy.id, deploy.product_id, test_id))
        db.flush()
    auditoria.registrar(
        db, entity="deploy", entity_id=deploy.id, action="criar", actor_id=ator_id,
        diff={
            "product_id": deploy.product_id, "version_label": deploy.version_label,
            "environment_id": deploy.environment_id,
            "itens": len(dados.items), "testes": len(set(dados.test_ids)),
        },
    )
    db.commit()
    return _montar(db, deploy)


def atualizar_deploy(db: Session, deploy_id: int, dados: DeployUpdate, ator_id: int) -> dict:
    deploy = _obter(db, deploy_id)
    _exigir_editavel(deploy)
    enviados = dados.model_dump(exclude_unset=True)

    if enviados.get("environment_id") is not None:
        _validar_ambiente(db, deploy.product_id, enviados["environment_id"])
    if enviados.get("responsible_id") is not None:
        _validar_responsavel(db, enviados["responsible_id"])

    mudancas: dict = {}
    for campo in ("environment_id", "version_label", "responsible_id", "description"):
        novo = enviados.get(campo)
        if novo is None:
            continue
        antigo = getattr(deploy, campo)
        if antigo != novo:
            mudancas[campo] = {"de": antigo, "para": novo}
            setattr(deploy, campo, novo)
    if enviados.get("deployed_at") is not None:
        novo = enviados["deployed_at"].replace(tzinfo=None)
        if novo != deploy.deployed_at:
            mudancas["deployed_at"] = {"de": str(deploy.deployed_at), "para": str(novo)}
            deploy.deployed_at = novo

    if dados.items is not None:
        atuais = [(i.key, i.title) for i in db.scalars(
            select(DeployItem).where(DeployItem.deploy_id == deploy.id).order_by(DeployItem.id)
        )]
        novos = [(i.key, i.title) for i in dados.items]
        if atuais != novos:
            for item in db.scalars(select(DeployItem).where(DeployItem.deploy_id == deploy.id)):
                db.delete(item)
            db.flush()
            for chave, titulo in novos:
                db.add(DeployItem(deploy_id=deploy.id, key=chave, title=titulo))
            mudancas["items"] = {"de": atuais, "para": novos}

    if mudancas:
        auditoria.registrar(
            db, entity="deploy", entity_id=deploy.id, action="atualizar",
            actor_id=ator_id, diff=mudancas,
        )
        db.commit()
    return _montar(db, deploy)


def adicionar_ao_checklist(db: Session, deploy_id: int, test_id: int, ator_id: int) -> dict:
    deploy = _obter(db, deploy_id)
    _exigir_editavel(deploy)
    execucao = _montar_execucao(db, deploy.id, deploy.product_id, test_id)
    db.add(execucao)
    db.flush()
    auditoria.registrar(
        db, entity="deploy", entity_id=deploy.id, action="checklist_adicionar",
        actor_id=ator_id, diff={"test_id": test_id, "execution_id": execucao.id},
    )
    db.commit()
    return _montar(db, deploy)


def remover_do_checklist(db: Session, deploy_id: int, execution_id: int, ator_id: int) -> dict:
    deploy = _obter(db, deploy_id)
    _exigir_editavel(deploy)
    execucao = db.get(Execution, execution_id)
    if execucao is None or execucao.deploy_id != deploy.id:
        raise NaoEncontrado("Item do checklist não encontrado.")
    if execucao.result != "nao_executado":
        raise Conflito("Este teste já tem resultado registrado e não pode ser removido.")
    db.delete(execucao)
    auditoria.registrar(
        db, entity="deploy", entity_id=deploy.id, action="checklist_remover",
        actor_id=ator_id, diff={"execution_id": execution_id},
    )
    db.commit()
    return _montar(db, deploy)
