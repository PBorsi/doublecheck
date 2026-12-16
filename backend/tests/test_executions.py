from app.main import app
from app.modules.deploys.models import Deploy


def _preparar(client, auth, com_arquivo=False):
    pid = client.post("/api/products", headers=auth, json={"name": "P"}).json()["id"]
    amb = client.post(
        f"/api/products/{pid}/environments", headers=auth,
        json={"name": "HML", "type": "homologacao"},
    ).json()["id"]
    corpo = {
        "name": "Upload", "criticality": "alta",
        "steps": [{"action": "Enviar", "data": "livro.zip", "expected": "ok"}],
        "expected_result": "Livro processado",
    }
    if com_arquivo:
        f = client.post("/api/files", headers=auth, files={"arquivo": ("base.zip", b"base")}).json()
        corpo["files"] = [{"file_id": f["id"], "role": "referencia"}]
    t = client.post(f"/api/products/{pid}/tests", headers=auth, json=corpo).json()["id"]
    d = client.post(
        "/api/deploys", headers=auth,
        json={
            "product_id": pid, "environment_id": amb, "version_label": "1.0",
            "deployed_at": "2026-12-15T10:00", "test_ids": [t],
        },
    ).json()
    return pid, t, d, d["checklist"][0]["execution_id"]


def _arquivo(client, auth, nome="evidencia.png", dados=b"png"):
    return client.post("/api/files", headers=auth, files={"arquivo": (nome, dados)}).json()["id"]


def test_exige_login(client):
    assert client.get("/api/executions/1").status_code == 401
    assert client.post("/api/executions/1/result", json={"result": "aprovado"}).status_code == 401
    assert client.post("/api/executions/1/attachments", json={}).status_code == 401


def test_abrir_execucao_mostra_instrucoes_e_arquivos(client, auth):
    _, _, _, ex = _preparar(client, auth, com_arquivo=True)
    r = client.get(f"/api/executions/{ex}", headers=auth).json()
    assert r["result"] == "nao_executado" and r["estado"] == "pendente"
    assert r["test"]["steps"][0]["action"] == "Enviar"
    assert r["test"]["files"][0]["filename"] == "base.zip"
    assert r["deploy"]["status"] == "aguardando_validacao"
    assert r["deploy"]["locked"] is False
    assert client.get("/api/executions/999", headers=auth).status_code == 404


def test_registrar_resultado_atualiza_deploy_e_historico(client, auth):
    _, _, d, ex = _preparar(client, auth)
    r = client.post(
        f"/api/executions/{ex}/result", headers=auth,
        json={"result": "aprovado", "notes": "tudo certo"},
    )
    assert r.status_code == 200, r.text
    dados = r.json()
    assert dados["result"] == "aprovado" and dados["estado"] == "concluido"
    assert dados["executed_by"] is not None and dados["finished_at"] is not None
    assert dados["deploy"]["status"] == "em_validacao"
    assert [e["to_result"] for e in dados["events"]] == ["aprovado"]
    # O checklist do deploy reflete o resultado.
    item = client.get(f"/api/deploys/{d['id']}", headers=auth).json()["checklist"][0]
    assert item["result"] == "aprovado" and item["estado"] == "concluido"


def test_reprovado_e_bloqueado_exigem_observacao(client, auth):
    _, _, _, ex = _preparar(client, auth)
    for resultado in ("reprovado", "bloqueado"):
        r = client.post(f"/api/executions/{ex}/result", headers=auth, json={"result": resultado})
        assert r.status_code == 422
        r = client.post(
            f"/api/executions/{ex}/result", headers=auth, json={"result": resultado, "notes": "   "}
        )
        assert r.status_code == 422
    # Nada foi gravado pelas tentativas inválidas.
    assert client.get(f"/api/executions/{ex}", headers=auth).json()["result"] == "nao_executado"
    ok = client.post(
        f"/api/executions/{ex}/result", headers=auth,
        json={"result": "reprovado", "notes": "Erro ao exportar"},
    )
    assert ok.status_code == 200


def test_resultado_invalido(client, auth):
    _, _, _, ex = _preparar(client, auth)
    r = client.post(f"/api/executions/{ex}/result", headers=auth, json={"result": "talvez"})
    assert r.status_code == 422


def test_reabrir_preserva_historico_e_volta_o_status(client, auth):
    _, _, d, ex = _preparar(client, auth)
    url = f"/api/executions/{ex}/result"
    client.post(url, headers=auth, json={"result": "reprovado", "notes": "falhou"})
    client.post(url, headers=auth, json={"result": "aprovado", "notes": "corrigido"})
    r = client.post(url, headers=auth, json={"result": "nao_executado"}).json()
    assert r["finished_at"] is None
    assert [(e["from_result"], e["to_result"]) for e in r["events"]] == [
        ("aprovado", "nao_executado"),
        ("reprovado", "aprovado"),
        ("nao_executado", "reprovado"),
    ]
    assert r["deploy"]["status"] == "aguardando_validacao"


def test_anexos_evidencia_e_resultado(client, auth):
    _, _, _, ex = _preparar(client, auth)
    f1, f2 = _arquivo(client, auth, "print.png"), _arquivo(client, auth, "saida.zip", b"zip")
    r = client.post(f"/api/executions/{ex}/attachments", headers=auth, json={"file_id": f1, "kind": "evidencia"})
    assert r.status_code == 201
    assert r.json()["estado"] == "em_andamento"  # anexar já inicia a execução
    r = client.post(f"/api/executions/{ex}/attachments", headers=auth, json={"file_id": f2, "kind": "resultado"})
    nomes = {(a["filename"], a["kind"]) for a in r.json()["attachments"]}
    assert nomes == {("print.png", "evidencia"), ("saida.zip", "resultado")}
    # duplicado e inexistente
    assert client.post(
        f"/api/executions/{ex}/attachments", headers=auth, json={"file_id": f1, "kind": "evidencia"}
    ).status_code == 409
    assert client.post(
        f"/api/executions/{ex}/attachments", headers=auth, json={"file_id": 999, "kind": "evidencia"}
    ).status_code == 422
    assert client.post(
        f"/api/executions/{ex}/attachments", headers=auth, json={"file_id": f1, "kind": "outro"}
    ).status_code == 422
    # remover
    anexo_id = r.json()["attachments"][0]["id"]
    r = client.delete(f"/api/executions/{ex}/attachments/{anexo_id}", headers=auth)
    assert len(r.json()["attachments"]) == 1
    assert client.delete(f"/api/executions/{ex}/attachments/9999", headers=auth).status_code == 404
    # O arquivo anexado continua baixável.
    assert client.get(f"/api/files/{f2}/download", headers=auth).content == b"zip"


def test_observacao_sem_resultado_marca_em_andamento(client, auth):
    _, _, _, ex = _preparar(client, auth)
    r = client.post(
        f"/api/executions/{ex}/result", headers=auth,
        json={"result": "nao_executado", "notes": "Aguardando massa de dados"},
    ).json()
    assert r["estado"] == "em_andamento"
    assert r["notes"] == "Aguardando massa de dados"
    assert r["deploy"]["status"] == "aguardando_validacao"


def test_deploy_decidido_trava_a_execucao(client, auth):
    _, _, d, ex = _preparar(client, auth)
    f = _arquivo(client, auth)
    with app.state.sessao_teste() as db:
        db.get(Deploy, d["id"]).status = "aprovado"
        db.commit()
    assert client.get(f"/api/executions/{ex}", headers=auth).json()["deploy"]["locked"] is True
    assert client.post(
        f"/api/executions/{ex}/result", headers=auth, json={"result": "aprovado"}
    ).status_code == 409
    assert client.post(
        f"/api/executions/{ex}/attachments", headers=auth, json={"file_id": f, "kind": "evidencia"}
    ).status_code == 409


def test_resultado_usa_a_versao_fixada_do_teste(client, auth):
    pid, t, _, ex = _preparar(client, auth)
    client.put(
        f"/api/products/{pid}/tests/{t}", headers=auth,
        json={"name": "Upload v2", "criticality": "alta", "steps": [{"action": "novo"}]},
    )
    r = client.get(f"/api/executions/{ex}", headers=auth).json()
    assert r["test"]["name"] == "Upload"
    assert r["test"]["version_no"] == 1
