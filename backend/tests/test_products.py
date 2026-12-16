def _criar_produto(client, auth, nome="Produto A"):
    r = client.post("/api/products", headers=auth, json={"name": nome, "description": "d"})
    assert r.status_code == 201, r.text
    return r.json()


def test_produtos_exigem_login(client):
    assert client.get("/api/products").status_code == 401
    assert client.post("/api/products", json={"name": "x"}).status_code == 401
    assert client.get("/api/products/1/environments").status_code == 401


def test_crud_produto(client, auth):
    p = _criar_produto(client, auth)
    assert p["active"] is True
    r = client.put(
        f"/api/products/{p['id']}", headers=auth, json={"description": "nova", "settings": {"a": 1}}
    )
    assert r.json()["description"] == "nova"
    assert r.json()["settings"] == {"a": 1}
    assert client.get(f"/api/products/{p['id']}", headers=auth).json()["name"] == "Produto A"


def test_nome_duplicado_e_vazio(client, auth):
    _criar_produto(client, auth)
    r = client.post("/api/products", headers=auth, json={"name": "Produto A"})
    assert r.status_code == 409
    r = client.post("/api/products", headers=auth, json={"name": "   "})
    assert r.status_code == 422


def test_arquivar_produto_some_da_lista(client, auth):
    p = _criar_produto(client, auth)
    client.put(f"/api/products/{p['id']}", headers=auth, json={"active": False})
    assert client.get("/api/products", headers=auth).json() == []
    todos = client.get("/api/products?incluir_inativos=true", headers=auth).json()
    assert len(todos) == 1


def test_ambiente_modulo_categoria(client, auth):
    p = _criar_produto(client, auth)
    base = f"/api/products/{p['id']}"
    r = client.post(
        f"{base}/environments", headers=auth,
        json={"name": "Homologação", "type": "homologacao", "url": "https://hml.exemplo.com"},
    )
    assert r.status_code == 201
    assert client.post(
        f"{base}/environments", headers=auth, json={"name": "X", "type": "invalido"}
    ).status_code == 422
    assert client.post(f"{base}/modules", headers=auth, json={"name": "Upload"}).status_code == 201
    assert client.post(f"{base}/categories", headers=auth, json={"name": "Exportação"}).status_code == 201
    assert client.post(f"{base}/modules", headers=auth, json={"name": "Upload"}).status_code == 409
    assert len(client.get(f"{base}/environments", headers=auth).json()) == 1


def test_isolamento_entre_produtos(client, auth):
    a = _criar_produto(client, auth, "A")
    b = _criar_produto(client, auth, "B")
    mod = client.post(
        f"/api/products/{a['id']}/modules", headers=auth, json={"name": "Upload"}
    ).json()
    # O mesmo nome pode existir em outro produto.
    assert client.post(
        f"/api/products/{b['id']}/modules", headers=auth, json={"name": "Upload"}
    ).status_code == 201
    # Mas o item de A não é acessível pela URL de B.
    url_b = f"/api/products/{b['id']}/modules/{mod['id']}"
    assert client.put(url_b, headers=auth, json={"name": "Hack"}).status_code == 404
    assert client.delete(url_b, headers=auth).status_code == 404
    lista_b = client.get(f"/api/products/{b['id']}/modules", headers=auth).json()
    assert all(m["product_id"] == b["id"] for m in lista_b)


def test_remover_item_e_auditar(client, auth):
    from sqlalchemy import select

    from app.main import app
    from app.modules.audit.models import AuditLog

    p = _criar_produto(client, auth)
    mod = client.post(
        f"/api/products/{p['id']}/modules", headers=auth, json={"name": "M"}
    ).json()
    r = client.delete(f"/api/products/{p['id']}/modules/{mod['id']}", headers=auth)
    assert r.status_code == 204
    with app.state.sessao_teste() as db:
        acoes = {
            (a.entity, a.action)
            for a in db.scalars(select(AuditLog).where(AuditLog.entity.in_(["product", "module"])))
        }
    assert {("product", "criar"), ("module", "criar"), ("module", "remover")} <= acoes


def test_produto_inexistente(client, auth):
    assert client.get("/api/products/999", headers=auth).status_code == 404
    assert client.get("/api/products/999/modules", headers=auth).status_code == 404
