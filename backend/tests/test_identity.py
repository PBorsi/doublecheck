from sqlalchemy import select

from app.main import app
from app.modules.audit.models import AuditLog
from app.modules.identity.models import User


def test_saude_e_publica(client):
    assert client.get("/api/saude").json() == {"status": "ok"}


def test_rotas_protegidas_exigem_login(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/users").status_code == 401
    assert client.post("/api/users", json={}).status_code == 401


def test_login_valido_e_me(client, usuario, auth):
    r = client.get("/api/auth/me", headers=auth)
    assert r.status_code == 200
    assert r.json()["email"] == usuario["email"]
    assert "password" not in r.json() and "password_hash" not in r.json()


def test_login_invalido(client, usuario):
    r = client.post(
        "/api/auth/login", json={"email": usuario["email"], "password": "errada"}
    )
    assert r.status_code == 401
    r = client.post(
        "/api/auth/login", json={"email": "ninguem@exemplo.com", "password": "x"}
    )
    assert r.status_code == 401


def test_token_invalido_e_rejeitado(client):
    r = client.get("/api/auth/me", headers={"Authorization": "Bearer abc"})
    assert r.status_code == 401


def test_senha_guardada_como_hash(client, usuario):
    with app.state.sessao_teste() as db:
        user = db.scalar(select(User))
        assert user.password_hash != usuario["password"]
        assert user.password_hash.startswith("$argon2")


def test_criar_usuario_e_auditar(client, auth):
    r = client.post(
        "/api/users",
        headers=auth,
        json={"name": "Maria", "email": "Maria@Exemplo.com", "password": "outra-senha-1"},
    )
    assert r.status_code == 201
    assert r.json()["email"] == "maria@exemplo.com"
    with app.state.sessao_teste() as db:
        registros = db.scalars(
            select(AuditLog).where(AuditLog.entity == "user", AuditLog.action == "criar")
        ).all()
        assert len(registros) == 2  # usuário do teste + Maria


def test_email_duplicado(client, auth, usuario):
    r = client.post(
        "/api/users",
        headers=auth,
        json={"name": "Dup", "email": usuario["email"], "password": "outra-senha-1"},
    )
    assert r.status_code == 409


def test_senha_curta_rejeitada(client, auth):
    r = client.post(
        "/api/users",
        headers=auth,
        json={"name": "X", "email": "x@exemplo.com", "password": "curta"},
    )
    assert r.status_code == 422
