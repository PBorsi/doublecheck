import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import criar_token
from app.modules.identity import service
from app.modules.identity.deps import usuario_atual
from app.modules.identity.models import User
from app.modules.identity.schemas import LoginIn, TokenOut, UserCreate, UserOut

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Acesso"])


@router.post("/auth/login", response_model=TokenOut)
def login(dados: LoginIn, db: Session = Depends(get_db)):
    user = service.autenticar(db, dados.email, dados.password)
    if user is None:
        logger.warning("Falha de login para %s", dados.email)
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "E-mail ou senha inválidos."
        )
    return TokenOut(access_token=criar_token(user.id))


@router.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(usuario_atual)):
    return user


@router.get("/users", response_model=list[UserOut])
def listar_usuarios(
    _: User = Depends(usuario_atual), db: Session = Depends(get_db)
):
    return db.scalars(select(User).order_by(User.name)).all()


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def criar_usuario(
    dados: UserCreate,
    atual: User = Depends(usuario_atual),
    db: Session = Depends(get_db),
):
    try:
        return service.criar_usuario(db, dados, ator_id=atual.id)
    except service.EmailJaCadastrado:
        raise HTTPException(status.HTTP_409_CONFLICT, "E-mail já cadastrado.")
