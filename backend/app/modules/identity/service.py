from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_senha, verificar_senha
from app.modules.audit import service as auditoria
from app.modules.identity.models import User
from app.modules.identity.schemas import UserCreate

# Hash fixo usado quando o e-mail não existe, para o tempo de resposta não revelar
# quais e-mails estão cadastrados.
_HASH_FALSO = hash_senha("senha-falsa-para-igualar-tempo")


class EmailJaCadastrado(Exception):
    pass


def buscar_por_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.lower()))


def autenticar(db: Session, email: str, senha: str) -> User | None:
    user = buscar_por_email(db, email)
    if user is None:
        verificar_senha(senha, _HASH_FALSO)
        return None
    if not verificar_senha(senha, user.password_hash) or not user.active:
        return None
    return user


def criar_usuario(db: Session, dados: UserCreate, ator_id: int | None) -> User:
    if buscar_por_email(db, dados.email):
        raise EmailJaCadastrado(dados.email)
    user = User(
        name=dados.name.strip(),
        email=dados.email.lower(),
        password_hash=hash_senha(dados.password),
    )
    db.add(user)
    db.flush()
    auditoria.registrar(
        db,
        entity="user",
        entity_id=user.id,
        action="criar",
        actor_id=ator_id,
        diff={"name": user.name, "email": user.email},
    )
    db.commit()
    return user
