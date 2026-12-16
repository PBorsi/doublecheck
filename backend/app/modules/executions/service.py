from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.audit import service as auditoria
from app.modules.deploys.models import STATUS_DECIDIDOS, Deploy
from app.modules.executions.models import (
    Execution,
    ExecutionAttachment,
    ExecutionEvent,
    estado_da_execucao,
)
from app.modules.executions.schemas import AnexoIn, ResultadoIn
from app.modules.files.models import StoredFile
from app.modules.products.service import Conflito, NaoEncontrado
from app.modules.test_library.models import TestCase, TestCaseVersion
from app.modules.test_library.service import DadoInvalido, dados_da_versao

_EXIGEM_OBSERVACAO = ("reprovado", "bloqueado")


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def _obter(db: Session, execution_id: int) -> tuple[Execution, Deploy]:
    execucao = db.get(Execution, execution_id)
    if execucao is None:
        raise NaoEncontrado("Execução não encontrada.")
    return execucao, db.get(Deploy, execucao.deploy_id)


def _exigir_editavel(deploy: Deploy) -> None:
    if deploy.status in STATUS_DECIDIDOS:
        raise Conflito("O deploy já tem decisão final registrada. A execução não pode ser alterada.")


def _atualizar_status_do_deploy(db: Session, deploy: Deploy) -> None:
    """Enquanto não há decisão final, o deploy fica 'em validação' se algum teste
    tiver resultado, e 'aguardando validação' se nenhum tiver."""
    if deploy.status in STATUS_DECIDIDOS:
        return
    db.flush()  # a sessão não faz flush automático; a consulta precisa ver o resultado novo
    algum = db.scalar(
        select(Execution.id)
        .where(Execution.deploy_id == deploy.id, Execution.result != "nao_executado")
        .limit(1)
    )
    deploy.status = "em_validacao" if algum else "aguardando_validacao"


def _montar(db: Session, execucao: Execution, deploy: Deploy) -> dict:
    versao = db.get(TestCaseVersion, execucao.test_case_version_id)
    caso = db.get(TestCase, versao.test_case_id)
    anexos = db.execute(
        select(ExecutionAttachment, StoredFile)
        .join(StoredFile, StoredFile.id == ExecutionAttachment.file_id)
        .where(ExecutionAttachment.execution_id == execucao.id)
        .order_by(ExecutionAttachment.id)
    ).all()
    eventos = db.scalars(
        select(ExecutionEvent)
        .where(ExecutionEvent.execution_id == execucao.id)
        .order_by(ExecutionEvent.id.desc())
    ).all()
    return {
        "id": execucao.id,
        "scope": execucao.scope,
        "result": execucao.result,
        "estado": estado_da_execucao(execucao.result, execucao.started_at),
        "executed_by": execucao.executed_by,
        "started_at": execucao.started_at,
        "finished_at": execucao.finished_at,
        "notes": execucao.notes,
        "deploy": {
            "id": deploy.id,
            "product_id": deploy.product_id,
            "environment_id": deploy.environment_id,
            "version_label": deploy.version_label,
            "status": deploy.status,
            "locked": deploy.status in STATUS_DECIDIDOS,
        },
        "test_case_id": caso.id,
        "test_kind": caso.kind,
        "test": dados_da_versao(db, versao),
        "attachments": [
            {
                "id": a.id, "kind": a.kind, "file_id": f.id, "filename": f.filename,
                "size": f.size, "created_by": a.created_by, "created_at": a.created_at,
            }
            for a, f in anexos
        ],
        "events": [
            {
                "actor_id": e.actor_id, "from_result": e.from_result,
                "to_result": e.to_result, "note": e.note, "at": e.at,
            }
            for e in eventos
        ],
    }


def obter_execucao(db: Session, execution_id: int) -> dict:
    execucao, deploy = _obter(db, execution_id)
    return _montar(db, execucao, deploy)


def registrar_resultado(
    db: Session, execution_id: int, dados: ResultadoIn, ator_id: int
) -> dict:
    execucao, deploy = _obter(db, execution_id)
    _exigir_editavel(deploy)
    observacao = dados.notes.strip()
    if dados.result in _EXIGEM_OBSERVACAO and not observacao:
        raise DadoInvalido("Informe uma observação para resultados Reprovado ou Bloqueado.")

    anterior = execucao.result
    agora = _agora()
    execucao.result = dados.result
    execucao.notes = observacao
    execucao.executed_by = ator_id
    if execucao.started_at is None and (dados.result != "nao_executado" or observacao):
        execucao.started_at = agora
    execucao.finished_at = agora if dados.result != "nao_executado" else None

    db.add(
        ExecutionEvent(
            execution_id=execucao.id, actor_id=ator_id, from_result=anterior,
            to_result=dados.result, note=observacao,
        )
    )
    _atualizar_status_do_deploy(db, deploy)
    auditoria.registrar(
        db, entity="execution", entity_id=execucao.id, action="resultado", actor_id=ator_id,
        diff={"de": anterior, "para": dados.result, "deploy_id": deploy.id},
    )
    db.commit()
    return _montar(db, execucao, deploy)


def anexar(db: Session, execution_id: int, dados: AnexoIn, ator_id: int) -> dict:
    execucao, deploy = _obter(db, execution_id)
    _exigir_editavel(deploy)
    if db.get(StoredFile, dados.file_id) is None:
        raise DadoInvalido("O arquivo informado não existe.")
    ja_existe = db.scalar(
        select(ExecutionAttachment.id).where(
            ExecutionAttachment.execution_id == execucao.id,
            ExecutionAttachment.file_id == dados.file_id,
        )
    )
    if ja_existe:
        raise Conflito("Este arquivo já está anexado à execução.")
    anexo = ExecutionAttachment(
        execution_id=execucao.id, file_id=dados.file_id, kind=dados.kind, created_by=ator_id
    )
    db.add(anexo)
    if execucao.started_at is None:
        execucao.started_at = _agora()
    db.flush()
    auditoria.registrar(
        db, entity="execution", entity_id=execucao.id, action="anexar", actor_id=ator_id,
        diff={"file_id": dados.file_id, "kind": dados.kind},
    )
    db.commit()
    return _montar(db, execucao, deploy)


def remover_anexo(db: Session, execution_id: int, attachment_id: int, ator_id: int) -> dict:
    execucao, deploy = _obter(db, execution_id)
    _exigir_editavel(deploy)
    anexo = db.get(ExecutionAttachment, attachment_id)
    if anexo is None or anexo.execution_id != execucao.id:
        raise NaoEncontrado("Anexo não encontrado.")
    auditoria.registrar(
        db, entity="execution", entity_id=execucao.id, action="desanexar", actor_id=ator_id,
        diff={"file_id": anexo.file_id, "kind": anexo.kind},
    )
    # O arquivo continua guardado em disco e no banco, para a rastreabilidade.
    db.delete(anexo)
    db.commit()
    return _montar(db, execucao, deploy)
