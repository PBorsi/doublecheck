import os

# Precisa vir antes de qualquer import de app.*, porque a configuração é lida na importação.
os.environ["SECRET_KEY"] = "chave-de-teste-com-mais-de-trinta-e-dois-caracteres"
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["LOG_DIR"] = "logs-teste"
os.environ["MAX_UPLOAD_MB"] = "1"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool

from app.core import database
from app.core.database import Base, get_db
from app.modules.files.storage import LocalFileStorage, obter_storage
from app.main import app
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


@pytest.fixture
def client(tmp_path):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    Sessao = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def _get_db():
        db = Sessao()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _get_db
    app.dependency_overrides[obter_storage] = lambda: LocalFileStorage(tmp_path / "storage")
    app.state.sessao_teste = Sessao
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def usuario(client):
    from app.modules.identity import service
    from app.modules.identity.schemas import UserCreate

    with app.state.sessao_teste() as db:
        service.criar_usuario(
            db,
            UserCreate(name="Teste", email="teste@exemplo.com", password="senha-segura-1"),
            ator_id=None,
        )
    return {"email": "teste@exemplo.com", "password": "senha-segura-1"}


@pytest.fixture
def auth(client, usuario):
    r = client.post("/api/auth/login", json=usuario)
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
