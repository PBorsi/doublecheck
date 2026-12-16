from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.audit import service as auditoria
from app.modules.products.models import Environment, Product, ProductModule, TestCategory


class NaoEncontrado(Exception):
    pass


class Conflito(Exception):
    def __init__(self, mensagem: str):
        super().__init__(mensagem)
        self.mensagem = mensagem


def _salvar(db: Session, mensagem_conflito: str) -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflito(mensagem_conflito)


# ---------- Produtos ----------


def listar_produtos(db: Session, incluir_inativos: bool = False) -> list[Product]:
    consulta = select(Product).order_by(Product.name)
    if not incluir_inativos:
        consulta = consulta.where(Product.active.is_(True))
    return list(db.scalars(consulta))


def obter_produto(db: Session, product_id: int) -> Product:
    produto = db.get(Product, product_id)
    if produto is None:
        raise NaoEncontrado("Produto não encontrado.")
    return produto


def criar_produto(db: Session, dados, ator_id: int) -> Product:
    produto = Product(**dados.model_dump())
    db.add(produto)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise Conflito("Já existe um produto com esse nome.")
    auditoria.registrar(
        db, entity="product", entity_id=produto.id, action="criar",
        actor_id=ator_id, diff=dados.model_dump(),
    )
    _salvar(db, "Já existe um produto com esse nome.")
    return produto


def atualizar_produto(db: Session, product_id: int, dados, ator_id: int) -> Product:
    produto = obter_produto(db, product_id)
    mudancas = {}
    for campo, valor in dados.model_dump(exclude_unset=True).items():
        if valor is None:
            continue
        antigo = getattr(produto, campo)
        if antigo != valor:
            mudancas[campo] = {"de": antigo, "para": valor}
            setattr(produto, campo, valor)
    if mudancas:
        auditoria.registrar(
            db, entity="product", entity_id=produto.id, action="atualizar",
            actor_id=ator_id, diff=mudancas,
        )
        _salvar(db, "Já existe um produto com esse nome.")
    return produto


# ---------- Itens de um produto (ambientes, módulos, categorias) ----------

_MODELOS = {
    "environment": (Environment, "ambiente"),
    "module": (ProductModule, "módulo"),
    "category": (TestCategory, "categoria"),
}


def listar_itens(db: Session, tipo: str, product_id: int):
    obter_produto(db, product_id)
    modelo, _ = _MODELOS[tipo]
    return list(
        db.scalars(
            select(modelo).where(modelo.product_id == product_id).order_by(modelo.name)
        )
    )


def _obter_item(db: Session, tipo: str, product_id: int, item_id: int):
    modelo, rotulo = _MODELOS[tipo]
    item = db.get(modelo, item_id)
    # O item precisa pertencer ao produto da URL, para não vazar dados entre produtos.
    if item is None or item.product_id != product_id:
        raise NaoEncontrado(f"{rotulo.capitalize()} não encontrado.")
    return item


def criar_item(db: Session, tipo: str, product_id: int, dados, ator_id: int):
    obter_produto(db, product_id)
    modelo, rotulo = _MODELOS[tipo]
    item = modelo(product_id=product_id, **dados.model_dump())
    db.add(item)
    mensagem = f"Já existe um {rotulo} com esse nome neste produto."
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise Conflito(mensagem)
    auditoria.registrar(
        db, entity=tipo, entity_id=item.id, action="criar", actor_id=ator_id,
        diff={"product_id": product_id, **dados.model_dump()},
    )
    _salvar(db, mensagem)
    return item


def atualizar_item(db: Session, tipo: str, product_id: int, item_id: int, dados, ator_id: int):
    item = _obter_item(db, tipo, product_id, item_id)
    _, rotulo = _MODELOS[tipo]
    mudancas = {}
    for campo, valor in dados.model_dump(exclude_unset=True).items():
        if valor is None:
            continue
        antigo = getattr(item, campo)
        if antigo != valor:
            mudancas[campo] = {"de": antigo, "para": valor}
            setattr(item, campo, valor)
    if mudancas:
        auditoria.registrar(
            db, entity=tipo, entity_id=item.id, action="atualizar",
            actor_id=ator_id, diff=mudancas,
        )
        _salvar(db, f"Já existe um {rotulo} com esse nome neste produto.")
    return item


def remover_item(db: Session, tipo: str, product_id: int, item_id: int, ator_id: int) -> None:
    item = _obter_item(db, tipo, product_id, item_id)
    _, rotulo = _MODELOS[tipo]
    auditoria.registrar(
        db, entity=tipo, entity_id=item.id, action="remover", actor_id=ator_id,
        diff={"product_id": product_id, "name": item.name},
    )
    db.delete(item)
    _salvar(db, f"Este {rotulo} está em uso e não pode ser removido.")
