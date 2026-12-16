import pytest
from sqlalchemy import select

from app.main import app
from app.modules.test_library.models import TestCaseVersion


def _produto(client, auth, nome="P"):
    return client.post("/api/products", headers=auth, json={"name": nome}).json()["id"]


def _teste(nome="Upload de livro", **extra):
    base = {
        "name": nome,
        "objective": "Verificar upload",
        "steps": [{"action": "Enviar o ZIP", "data": "livro.zip", "expected": "Processa"}],
        "expected_result": "Livro aparece na lista",
        "criticality": "alta",
        "est_minutes": 10,
    }
    base.update(extra)
    return base


def _arquivo(client, auth, nome="ref.zip"):
    return client.post("/api/files", headers=auth, files={"arquivo": (nome, b"dados")}).json()["id"]


def test_exige_login(client):
    assert client.get("/api/products/1/tests").status_code == 401
    assert client.post("/api/products/1/tests", json={}).status_code == 401


def test_criar_e_obter(client, auth):
    pid = _produto(client, auth)
    r = client.post(f"/api/products/{pid}/tests", headers=auth, json=_teste())
    assert r.status_code == 201, r.text
    t = r.json()
    assert t["version"]["version_no"] == 1
    assert t["version"]["steps"][0]["action"] == "Enviar o ZIP"
    got = client.get(f"/api/products/{pid}/tests/{t['id']}", headers=auth).json()
    assert got["version"]["criticality"] == "alta"


def test_editar_conteudo_cria_nova_versao_e_preserva_a_antiga(client, auth):
    pid = _produto(client, auth)
    t = client.post(f"/api/products/{pid}/tests", headers=auth, json=_teste()).json()
    url = f"/api/products/{pid}/tests/{t['id']}"
    r = client.put(url, headers=auth, json=_teste(name="Upload v2", change_note="Renomeado"))
    assert r.json()["version"]["version_no"] == 2
    assert r.json()["version"]["name"] == "Upload v2"

    v1 = client.get(f"{url}/versions/1", headers=auth).json()
    assert v1["version"]["name"] == "Upload de livro"  # histórico intacto
    versoes = client.get(f"{url}/versions", headers=auth).json()
    assert [v["version_no"] for v in versoes] == [2, 1]
    assert versoes[0]["change_note"] == "Renomeado"


def test_salvar_sem_mudanca_nao_cria_versao(client, auth):
    pid = _produto(client, auth)
    t = client.post(f"/api/products/{pid}/tests", headers=auth, json=_teste()).json()
    url = f"/api/products/{pid}/tests/{t['id']}"
    r = client.put(url, headers=auth, json=_teste())
    assert r.json()["version"]["version_no"] == 1
    assert len(client.get(f"{url}/versions", headers=auth).json()) == 1


def test_mudar_classificacao_nao_cria_versao(client, auth):
    pid = _produto(client, auth)
    mod = client.post(f"/api/products/{pid}/modules", headers=auth, json={"name": "Upload"}).json()
    t = client.post(f"/api/products/{pid}/tests", headers=auth, json=_teste()).json()
    url = f"/api/products/{pid}/tests/{t['id']}"
    r = client.put(url, headers=auth, json=_teste(module_id=mod["id"]))
    assert r.json()["module_id"] == mod["id"]
    assert r.json()["version"]["version_no"] == 1


def test_arquivos_por_versao(client, auth):
    pid = _produto(client, auth)
    f1, f2 = _arquivo(client, auth, "entrada.zip"), _arquivo(client, auth, "ref.zip")
    t = client.post(
        f"/api/products/{pid}/tests", headers=auth,
        json=_teste(files=[{"file_id": f1, "role": "entrada"}]),
    ).json()
    url = f"/api/products/{pid}/tests/{t['id']}"
    r = client.put(
        url, headers=auth,
        json=_teste(files=[{"file_id": f1, "role": "entrada"}, {"file_id": f2, "role": "referencia"}]),
    )
    assert r.json()["version"]["version_no"] == 2
    assert len(r.json()["version"]["files"]) == 2
    antiga = client.get(f"{url}/versions/1", headers=auth).json()
    assert [a["filename"] for a in antiga["version"]["files"]] == ["entrada.zip"]


def test_referencias_invalidas(client, auth):
    a, b = _produto(client, auth, "A"), _produto(client, auth, "B")
    mod_b = client.post(f"/api/products/{b}/modules", headers=auth, json={"name": "M"}).json()
    r = client.post(
        f"/api/products/{a}/tests", headers=auth, json=_teste(module_id=mod_b["id"])
    )
    assert r.status_code == 422
    r = client.post(
        f"/api/products/{a}/tests", headers=auth,
        json=_teste(files=[{"file_id": 999, "role": "apoio"}]),
    )
    assert r.status_code == 422


def test_isolamento_entre_produtos(client, auth):
    a, b = _produto(client, auth, "A"), _produto(client, auth, "B")
    t = client.post(f"/api/products/{a}/tests", headers=auth, json=_teste()).json()
    assert client.get(f"/api/products/{b}/tests/{t['id']}", headers=auth).status_code == 404
    assert client.put(
        f"/api/products/{b}/tests/{t['id']}", headers=auth, json=_teste()
    ).status_code == 404
    assert client.get(f"/api/products/{b}/tests", headers=auth).json() == []


def test_filtros_e_arquivamento(client, auth):
    pid = _produto(client, auth)
    mod = client.post(f"/api/products/{pid}/modules", headers=auth, json={"name": "Exportação"}).json()
    client.post(f"/api/products/{pid}/tests", headers=auth, json=_teste("Exportar ZIP", criticality="critica", module_id=mod["id"]))
    t2 = client.post(f"/api/products/{pid}/tests", headers=auth, json=_teste("Login", criticality="baixa")).json()
    base = f"/api/products/{pid}/tests"
    assert len(client.get(base, headers=auth).json()) == 2
    assert [x["name"] for x in client.get(f"{base}?criticality=critica", headers=auth).json()] == ["Exportar ZIP"]
    assert [x["name"] for x in client.get(f"{base}?module_id={mod['id']}", headers=auth).json()] == ["Exportar ZIP"]
    assert [x["name"] for x in client.get(f"{base}?q=logi", headers=auth).json()] == ["Login"]
    client.put(f"{base}/{t2['id']}", headers=auth, json=_teste("Login", criticality="baixa", active=False))
    assert len(client.get(base, headers=auth).json()) == 1
    assert len(client.get(f"{base}?incluir_inativos=true", headers=auth).json()) == 2


def test_versao_nao_pode_ser_alterada_nem_removida(client, auth):
    pid = _produto(client, auth)
    client.post(f"/api/products/{pid}/tests", headers=auth, json=_teste())
    with app.state.sessao_teste() as db:
        versao = db.scalar(select(TestCaseVersion))
        versao.name = "Adulterado"
        with pytest.raises(RuntimeError):
            db.commit()
        db.rollback()
        versao = db.scalar(select(TestCaseVersion))
        db.delete(versao)
        with pytest.raises(RuntimeError):
            db.commit()
        db.rollback()
        assert db.scalar(select(TestCaseVersion)).name == "Upload de livro"


def test_validacoes(client, auth):
    pid = _produto(client, auth)
    url = f"/api/products/{pid}/tests"
    assert client.post(url, headers=auth, json=_teste(name="  ")).status_code == 422
    assert client.post(url, headers=auth, json=_teste(criticality="urgente")).status_code == 422
    assert client.post(url, headers=auth, json=_teste(steps=[{"action": ""}])).status_code == 422
    assert client.post("/api/products/999/tests", headers=auth, json=_teste()).status_code == 404
