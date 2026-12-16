from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.identity.deps import usuario_atual
from app.modules.identity.models import User
from app.modules.products import service
from app.modules.products.schemas import (
    EnvironmentCreate,
    EnvironmentOut,
    EnvironmentUpdate,
    NomeCreate,
    NomeOut,
    ProductCreate,
    ProductOut,
    ProductUpdate,
)

# Todas as rotas deste módulo exigem usuário autenticado.
router = APIRouter(tags=["Produtos"], dependencies=[Depends(usuario_atual)])


def _erro(exc: Exception) -> HTTPException:
    if isinstance(exc, service.NaoEncontrado):
        return HTTPException(status.HTTP_404_NOT_FOUND, str(exc))
    if isinstance(exc, service.Conflito):
        return HTTPException(status.HTTP_409_CONFLICT, exc.mensagem)
    raise exc


# ---------- Produtos ----------


@router.get("/products", response_model=list[ProductOut])
def listar_produtos(incluir_inativos: bool = False, db: Session = Depends(get_db)):
    return service.listar_produtos(db, incluir_inativos)


@router.post("/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def criar_produto(
    dados: ProductCreate, atual: User = Depends(usuario_atual), db: Session = Depends(get_db)
):
    try:
        return service.criar_produto(db, dados, atual.id)
    except (service.Conflito, service.NaoEncontrado) as exc:
        raise _erro(exc)


@router.get("/products/{product_id}", response_model=ProductOut)
def obter_produto(product_id: int, db: Session = Depends(get_db)):
    try:
        return service.obter_produto(db, product_id)
    except service.NaoEncontrado as exc:
        raise _erro(exc)


@router.put("/products/{product_id}", response_model=ProductOut)
def atualizar_produto(
    product_id: int,
    dados: ProductUpdate,
    atual: User = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    try:
        return service.atualizar_produto(db, product_id, dados, atual.id)
    except (service.Conflito, service.NaoEncontrado) as exc:
        raise _erro(exc)


# ---------- Itens do produto ----------


def _registrar_itens(tipo: str, caminho: str, create, update, out):
    base = f"/products/{{product_id}}/{caminho}"

    @router.get(base, response_model=list[out], name=f"listar_{tipo}")
    def listar(product_id: int, db: Session = Depends(get_db)):
        try:
            return service.listar_itens(db, tipo, product_id)
        except service.NaoEncontrado as exc:
            raise _erro(exc)

    @router.post(base, response_model=out, status_code=status.HTTP_201_CREATED, name=f"criar_{tipo}")
    def criar(
        product_id: int,
        dados: create,  # type: ignore[valid-type]
        atual: User = Depends(usuario_atual),
        db: Session = Depends(get_db),
    ):
        try:
            return service.criar_item(db, tipo, product_id, dados, atual.id)
        except (service.Conflito, service.NaoEncontrado) as exc:
            raise _erro(exc)

    @router.put(base + "/{item_id}", response_model=out, name=f"atualizar_{tipo}")
    def atualizar(
        product_id: int,
        item_id: int,
        dados: update,  # type: ignore[valid-type]
        atual: User = Depends(usuario_atual),
        db: Session = Depends(get_db),
    ):
        try:
            return service.atualizar_item(db, tipo, product_id, item_id, dados, atual.id)
        except (service.Conflito, service.NaoEncontrado) as exc:
            raise _erro(exc)

    @router.delete(base + "/{item_id}", status_code=status.HTTP_204_NO_CONTENT, name=f"remover_{tipo}")
    def remover(
        product_id: int,
        item_id: int,
        atual: User = Depends(usuario_atual),
        db: Session = Depends(get_db),
    ):
        try:
            service.remover_item(db, tipo, product_id, item_id, atual.id)
        except (service.Conflito, service.NaoEncontrado) as exc:
            raise _erro(exc)
        return Response(status_code=status.HTTP_204_NO_CONTENT)


_registrar_itens("environment", "environments", EnvironmentCreate, EnvironmentUpdate, EnvironmentOut)
_registrar_itens("module", "modules", NomeCreate, NomeCreate, NomeOut)
_registrar_itens("category", "categories", NomeCreate, NomeCreate, NomeOut)
