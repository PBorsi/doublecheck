from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.executions import service
from app.modules.executions.schemas import AnexoIn, ExecucaoOut, ResultadoIn
from app.modules.identity.deps import usuario_atual
from app.modules.identity.models import User
from app.modules.products.service import Conflito, NaoEncontrado
from app.modules.test_library.service import DadoInvalido

# Todas as rotas exigem usuário autenticado.
router = APIRouter(tags=["Execuções"], dependencies=[Depends(usuario_atual)])

_ERROS = (NaoEncontrado, Conflito, DadoInvalido)


def _traduzir(exc: Exception) -> HTTPException:
    if isinstance(exc, NaoEncontrado):
        return HTTPException(status.HTTP_404_NOT_FOUND, str(exc))
    if isinstance(exc, Conflito):
        return HTTPException(status.HTTP_409_CONFLICT, exc.mensagem)
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc))


@router.get("/executions/{execution_id}", response_model=ExecucaoOut)
def obter(execution_id: int, db: Session = Depends(get_db)):
    try:
        return service.obter_execucao(db, execution_id)
    except _ERROS as exc:
        raise _traduzir(exc)


@router.post("/executions/{execution_id}/result", response_model=ExecucaoOut)
def resultado(
    execution_id: int,
    dados: ResultadoIn,
    atual: User = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    try:
        return service.registrar_resultado(db, execution_id, dados, atual.id)
    except _ERROS as exc:
        db.rollback()
        raise _traduzir(exc)


@router.post(
    "/executions/{execution_id}/attachments",
    response_model=ExecucaoOut,
    status_code=status.HTTP_201_CREATED,
)
def anexar(
    execution_id: int,
    dados: AnexoIn,
    atual: User = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    try:
        return service.anexar(db, execution_id, dados, atual.id)
    except _ERROS as exc:
        db.rollback()
        raise _traduzir(exc)


@router.delete("/executions/{execution_id}/attachments/{attachment_id}", response_model=ExecucaoOut)
def desanexar(
    execution_id: int,
    attachment_id: int,
    atual: User = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    try:
        return service.remover_anexo(db, execution_id, attachment_id, atual.id)
    except _ERROS as exc:
        db.rollback()
        raise _traduzir(exc)
