from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.deploys import service
from app.modules.deploys.models import STATUS
from app.modules.deploys.schemas import (
    ChecklistAdd,
    DeployCreate,
    DeployOut,
    DeployResumo,
    DeployUpdate,
)
from app.modules.identity.deps import usuario_atual
from app.modules.identity.models import User
from app.modules.products.service import Conflito, NaoEncontrado
from app.modules.test_library.service import DadoInvalido

# Todas as rotas exigem usuário autenticado.
router = APIRouter(tags=["Deploys"], dependencies=[Depends(usuario_atual)])


def _traduzir(exc: Exception) -> HTTPException:
    if isinstance(exc, NaoEncontrado):
        return HTTPException(status.HTTP_404_NOT_FOUND, str(exc))
    if isinstance(exc, Conflito):
        return HTTPException(status.HTTP_409_CONFLICT, exc.mensagem)
    if isinstance(exc, DadoInvalido):
        return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc))
    raise exc


_ERROS = (NaoEncontrado, Conflito, DadoInvalido)


@router.get("/deploys", response_model=list[DeployResumo])
def listar(
    product_id: int | None = None,
    environment_id: int | None = None,
    status_deploy: str | None = None,
    q: str | None = None,
    db: Session = Depends(get_db),
):
    if status_deploy and status_deploy not in STATUS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Status inválido.")
    return service.listar_deploys(
        db, product_id=product_id, environment_id=environment_id,
        status=status_deploy, busca=q,
    )


@router.post("/deploys", response_model=DeployOut, status_code=status.HTTP_201_CREATED)
def criar(
    dados: DeployCreate, atual: User = Depends(usuario_atual), db: Session = Depends(get_db)
):
    try:
        return service.criar_deploy(db, dados, atual.id)
    except _ERROS as exc:
        db.rollback()
        raise _traduzir(exc)


@router.get("/deploys/{deploy_id}", response_model=DeployOut)
def obter(deploy_id: int, db: Session = Depends(get_db)):
    try:
        return service.obter_deploy(db, deploy_id)
    except _ERROS as exc:
        raise _traduzir(exc)


@router.put("/deploys/{deploy_id}", response_model=DeployOut)
def atualizar(
    deploy_id: int,
    dados: DeployUpdate,
    atual: User = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    try:
        return service.atualizar_deploy(db, deploy_id, dados, atual.id)
    except _ERROS as exc:
        db.rollback()
        raise _traduzir(exc)


@router.post(
    "/deploys/{deploy_id}/checklist", response_model=DeployOut, status_code=status.HTTP_201_CREATED
)
def adicionar(
    deploy_id: int,
    dados: ChecklistAdd,
    atual: User = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    try:
        return service.adicionar_ao_checklist(db, deploy_id, dados.test_id, atual.id)
    except _ERROS as exc:
        db.rollback()
        raise _traduzir(exc)


@router.delete("/deploys/{deploy_id}/checklist/{execution_id}", response_model=DeployOut)
def remover(
    deploy_id: int,
    execution_id: int,
    atual: User = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    try:
        return service.remover_do_checklist(db, deploy_id, execution_id, atual.id)
    except _ERROS as exc:
        db.rollback()
        raise _traduzir(exc)
