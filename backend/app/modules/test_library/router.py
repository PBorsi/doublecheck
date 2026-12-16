from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.identity.deps import usuario_atual
from app.modules.identity.models import User
from app.modules.products.service import NaoEncontrado
from app.modules.test_library import service
from app.modules.test_library.schemas import (
    Criticidade,
    TesteIn,
    TesteOut,
    TesteResumo,
    VersaoResumo,
)

# Todas as rotas exigem usuário autenticado.
router = APIRouter(tags=["Biblioteca de testes"], dependencies=[Depends(usuario_atual)])


def _traduzir(exc: Exception) -> HTTPException:
    if isinstance(exc, NaoEncontrado):
        return HTTPException(status.HTTP_404_NOT_FOUND, str(exc))
    if isinstance(exc, service.DadoInvalido):
        return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc))
    raise exc


@router.get("/products/{product_id}/tests", response_model=list[TesteResumo])
def listar(
    product_id: int,
    module_id: int | None = None,
    category_id: int | None = None,
    criticality: Criticidade | None = None,
    q: str | None = None,
    incluir_inativos: bool = False,
    tipo: Literal["padrao", "especifico", "todos"] = "padrao",
    db: Session = Depends(get_db),
):
    try:
        return service.listar_testes(
            db, product_id, module_id=module_id, category_id=category_id,
            criticality=criticality, busca=q, incluir_inativos=incluir_inativos,
            kind=None if tipo == "todos" else tipo,
        )
    except NaoEncontrado as exc:
        raise _traduzir(exc)


@router.post(
    "/products/{product_id}/tests", response_model=TesteOut, status_code=status.HTTP_201_CREATED
)
def criar(
    product_id: int,
    dados: TesteIn,
    atual: User = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    try:
        return service.criar_teste(db, product_id, dados, atual.id)
    except (NaoEncontrado, service.DadoInvalido) as exc:
        raise _traduzir(exc)


@router.get("/products/{product_id}/tests/{test_id}", response_model=TesteOut)
def obter(product_id: int, test_id: int, db: Session = Depends(get_db)):
    try:
        return service.obter_teste(db, product_id, test_id)
    except NaoEncontrado as exc:
        raise _traduzir(exc)


@router.put("/products/{product_id}/tests/{test_id}", response_model=TesteOut)
def atualizar(
    product_id: int,
    test_id: int,
    dados: TesteIn,
    atual: User = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    try:
        return service.atualizar_teste(db, product_id, test_id, dados, atual.id)
    except (NaoEncontrado, service.DadoInvalido) as exc:
        raise _traduzir(exc)


@router.get("/products/{product_id}/tests/{test_id}/versions", response_model=list[VersaoResumo])
def versoes(product_id: int, test_id: int, db: Session = Depends(get_db)):
    try:
        return service.listar_versoes(db, product_id, test_id)
    except NaoEncontrado as exc:
        raise _traduzir(exc)


@router.get("/products/{product_id}/tests/{test_id}/versions/{version_no}", response_model=TesteOut)
def versao(product_id: int, test_id: int, version_no: int, db: Session = Depends(get_db)):
    try:
        return service.obter_versao(db, product_id, test_id, version_no)
    except NaoEncontrado as exc:
        raise _traduzir(exc)
