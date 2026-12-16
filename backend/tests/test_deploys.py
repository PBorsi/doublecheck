from sqlalchemy import select

from app.main import app
from app.modules.deploys.models import Deploy
from app.modules.executions.models import Execution


def _produto(client, auth, nome="P"):
    pid = client.post("/api/products", headers=auth, json={"name": nome}).json()["id"]
    amb = client.post(
        f"/api/products/{pid}/environments", headers=auth,
        json={"name": "HML", "type": "homologacao"},
    ).json()["id"]
    return pid, amb


def _teste(client, auth, pid, nome="T", **extra):
    corpo = {"name": nome, "criticality": "alta", "steps": [{"action": "a"}]}
    corpo.update(extra)
    r = client.post(f"/api/products/{pid}/tests", headers=auth, json=corpo)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _deploy(client, auth, pid, amb, **extra):
    corpo = {
        "product_id": pid, "environment_id": amb, "version_label": "1.0.0",
        "deployed_at": "2026-12-15T10:00:00", "description": "d",
    }
    corpo.update(extra)
    return client.post("/api/deploys", headers=auth, json=corpo)


def test_exige_login(client):
    assert client.get("/api/deploys").status_code == 401
    assert client.post("/api/deploys", json={}).status_code == 401
    assert client.get("/api/deploys/1").status_code == 401


def test_criar_deploy_com_checklist_e_status_inicial(client, auth):
    pid, amb = _produto(client, auth)
    t1, t2 = _teste(client, auth, pid, "Login"), _teste(client, auth, pid, "Upload", criticality="critica")
    r = _deploy(
        client, auth, pid, amb, test_ids=[t1, t2, t1],
        items=[{"key": "PROJ-1", "title": "Melhoria"}],
    )
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["status"] == "aguardando_validacao"
    assert [i["name"] for i in d["checklist"]] == ["Upload", "Login"]  # crítica primeiro
    assert all(i["scope"] == "padrao" and i["result"] == "nao_executado" for i in d["checklist"])
    assert d["items"] == [{"key": "PROJ-1", "title": "Melhoria"}]


def test_checklist_preserva_a_versao_do_teste(client, auth):
    pid, amb = _produto(client, auth)
    t = _teste(client, auth, pid, "Login")
    d = _deploy(client, auth, pid, amb, test_ids=[t]).json()
    client.put(
        f"/api/products/{pid}/tests/{t}", headers=auth,
        json={"name": "Login v2", "criticality": "alta", "steps": [{"action": "a"}]},
    )
    depois = client.get(f"/api/deploys/{d['id']}", headers=auth).json()
    assert depois["checklist"][0]["name"] == "Login"
    assert depois["checklist"][0]["version_no"] == 1
    d2 = _deploy(client, auth, pid, amb, version_label="1.0.1", test_ids=[t]).json()
    assert d2["checklist"][0]["version_no"] == 2


def test_referencias_invalidas(client, auth):
    pid, amb = _produto(client, auth, "A")
    pid_b, amb_b = _produto(client, auth, "B")
    t_b = _teste(client, auth, pid_b)
    assert _deploy(client, auth, pid, amb_b).status_code == 422  # ambiente de outro produto
    assert _deploy(client, auth, pid, amb, test_ids=[t_b]).status_code == 422  # teste de outro
    assert _deploy(client, auth, pid, amb, responsible_id=999).status_code == 422
    assert _deploy(client, auth, 999, amb).status_code == 404
    assert _deploy(client, auth, pid, amb, version_label="  ").status_code == 422
    # falha no meio não deixa deploy pela metade
    assert client.get("/api/deploys", headers=auth).json() == []


def test_teste_arquivado_nao_entra(client, auth):
    pid, amb = _produto(client, auth)
    t = _teste(client, auth, pid)
    client.put(
        f"/api/products/{pid}/tests/{t}", headers=auth,
        json={"name": "T", "criticality": "alta", "steps": [{"action": "a"}], "active": False},
    )
    assert _deploy(client, auth, pid, amb, test_ids=[t]).status_code == 422


def test_teste_especifico(client, auth):
    pid, amb = _produto(client, auth)
    padrao = _teste(client, auth, pid, "Regressão")
    especifico = _teste(client, auth, pid, "Demanda 42", kind="especifico")
    # A biblioteca padrão não lista testes específicos, mas o filtro "todos" lista.
    nomes = [t["name"] for t in client.get(f"/api/products/{pid}/tests", headers=auth).json()]
    assert nomes == ["Regressão"]
    todos = client.get(f"/api/products/{pid}/tests?tipo=todos", headers=auth).json()
    assert len(todos) == 2
    d = _deploy(client, auth, pid, amb, test_ids=[padrao]).json()
    r = client.post(f"/api/deploys/{d['id']}/checklist", headers=auth, json={"test_id": especifico})
    assert r.status_code == 201
    escopos = {i["name"]: i["scope"] for i in r.json()["checklist"]}
    assert escopos == {"Regressão": "padrao", "Demanda 42": "especifico"}
    # duplicado
    assert client.post(
        f"/api/deploys/{d['id']}/checklist", headers=auth, json={"test_id": especifico}
    ).status_code == 409


def test_remover_do_checklist(client, auth):
    pid, amb = _produto(client, auth)
    t1, t2 = _teste(client, auth, pid, "A"), _teste(client, auth, pid, "B")
    d = _deploy(client, auth, pid, amb, test_ids=[t1, t2]).json()
    ex_a, ex_b = d["checklist"][0]["execution_id"], d["checklist"][1]["execution_id"]
    with app.state.sessao_teste() as db:
        db.get(Execution, ex_a).result = "aprovado"
        db.commit()
    url = f"/api/deploys/{d['id']}/checklist"
    assert client.delete(f"{url}/{ex_a}", headers=auth).status_code == 409  # já executado
    r = client.delete(f"{url}/{ex_b}", headers=auth)
    assert r.status_code == 200
    assert len(r.json()["checklist"]) == 1
    assert client.delete(f"{url}/9999", headers=auth).status_code == 404


def test_atualizar_e_travar_apos_decisao(client, auth):
    pid, amb = _produto(client, auth)
    t = _teste(client, auth, pid)
    d = _deploy(client, auth, pid, amb).json()
    url = f"/api/deploys/{d['id']}"
    r = client.put(
        url, headers=auth,
        json={"version_label": "2.0.0", "items": [{"key": "X-1", "title": "t"}]},
    )
    assert r.status_code == 200
    assert r.json()["version_label"] == "2.0.0"
    assert r.json()["items"] == [{"key": "X-1", "title": "t"}]
    with app.state.sessao_teste() as db:
        db.get(Deploy, d["id"]).status = "aprovado"
        db.commit()
    assert client.put(url, headers=auth, json={"description": "x"}).status_code == 409
    assert client.post(f"{url}/checklist", headers=auth, json={"test_id": t}).status_code == 409


def test_listar_com_filtros_e_contagem(client, auth):
    pid, amb = _produto(client, auth)
    t1, t2 = _teste(client, auth, pid, "A"), _teste(client, auth, pid, "B")
    d1 = _deploy(client, auth, pid, amb, version_label="1.0.0", test_ids=[t1, t2]).json()
    _deploy(client, auth, pid, amb, version_label="2.0.0")
    with app.state.sessao_teste() as db:
        ex = db.scalars(select(Execution).where(Execution.deploy_id == d1["id"])).first()
        ex.result = "aprovado"
        db.commit()
    lista = client.get("/api/deploys", headers=auth).json()
    assert len(lista) == 2
    por_versao = {d["version_label"]: d for d in lista}
    assert (por_versao["1.0.0"]["total"], por_versao["1.0.0"]["executados"]) == (2, 1)
    assert (por_versao["2.0.0"]["total"], por_versao["2.0.0"]["executados"]) == (0, 0)
    assert len(client.get("/api/deploys?q=2.0", headers=auth).json()) == 1
    assert len(client.get(f"/api/deploys?product_id={pid}", headers=auth).json()) == 2
    assert client.get("/api/deploys?product_id=999", headers=auth).json() == []
    assert client.get("/api/deploys?status_deploy=invalido", headers=auth).status_code == 422
