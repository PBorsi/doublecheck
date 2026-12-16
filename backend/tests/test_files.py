def _enviar(client, auth, nome="a.zip", conteudo=b"conteudo", tipo="application/zip"):
    return client.post("/api/files", headers=auth, files={"arquivo": (nome, conteudo, tipo)})


def test_arquivos_exigem_login(client):
    assert client.post("/api/files", files={"arquivo": ("a", b"x")}).status_code == 401
    assert client.get("/api/files/1/download").status_code == 401


def test_enviar_e_baixar(client, auth):
    import hashlib

    r = _enviar(client, auth, "livro original.zip", b"abc123")
    assert r.status_code == 201
    dados = r.json()
    assert dados["size"] == 6
    assert dados["sha256"] == hashlib.sha256(b"abc123").hexdigest()
    d = client.get(f"/api/files/{dados['id']}/download", headers=auth)
    assert d.status_code == 200
    assert d.content == b"abc123"
    assert d.headers["content-type"] == "application/octet-stream"
    assert d.headers["content-disposition"].startswith("attachment")
    assert d.headers["x-content-type-options"] == "nosniff"


def test_limite_de_tamanho(client, auth, tmp_path):
    r = _enviar(client, auth, "grande.bin", b"0" * (1024 * 1024 + 1))
    assert r.status_code == 413
    # Nenhum arquivo parcial deve sobrar no disco.
    armazenados = [p for p in (tmp_path / "storage").rglob("*") if p.is_file()]
    assert armazenados == []


def test_nome_com_caminho_e_sanitizado(client, auth):
    r = _enviar(client, auth, "../../etc/passwd")
    assert r.json()["filename"] == "passwd"
    r = _enviar(client, auth, "C:\\Windows\\sistema.zip")
    assert r.json()["filename"] == "sistema.zip"


def test_arquivo_inexistente(client, auth):
    assert client.get("/api/files/999/download", headers=auth).status_code == 404
