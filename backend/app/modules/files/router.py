import logging
import ntpath
import re
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.modules.audit import service as auditoria
from app.modules.files.models import StoredFile
from app.modules.files.storage import FileStorage, TamanhoExcedido, nova_chave, obter_storage
from app.modules.identity.deps import usuario_atual
from app.modules.identity.models import User
from pydantic import BaseModel, ConfigDict

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Arquivos"])


class FileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    size: int
    sha256: str
    mime: str


def _nome_seguro(nome: str | None) -> str:
    # Remove qualquer caminho e caracteres de controle. Usado só como rótulo e no download.
    base = ntpath.basename((nome or "").replace("\\", "/").split("/")[-1])
    base = re.sub(r"[\x00-\x1f\x7f]", "", base).strip()
    return (base or "arquivo")[:255]


@router.post("/files", response_model=FileOut, status_code=status.HTTP_201_CREATED)
def enviar_arquivo(
    arquivo: UploadFile,
    atual: User = Depends(usuario_atual),
    db: Session = Depends(get_db),
    storage: FileStorage = Depends(obter_storage),
):
    limite_mb = get_settings().max_upload_mb
    chave = nova_chave()
    try:
        tamanho, sha = storage.save(chave, arquivo.file, limite_mb * 1024 * 1024)
    except TamanhoExcedido:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE,
            f"O arquivo excede o limite de {limite_mb} MB.",
        )
    registro = StoredFile(
        storage_key=chave,
        filename=_nome_seguro(arquivo.filename),
        size=tamanho,
        sha256=sha,
        mime=(arquivo.content_type or "")[:150],
        uploaded_by=atual.id,
    )
    try:
        db.add(registro)
        db.flush()
        auditoria.registrar(
            db, entity="file", entity_id=registro.id, action="enviar", actor_id=atual.id,
            diff={"filename": registro.filename, "size": tamanho, "sha256": sha},
        )
        db.commit()
    except Exception:
        db.rollback()
        storage.delete(chave)
        raise
    return registro


@router.get("/files/{file_id}", response_model=FileOut)
def dados_do_arquivo(
    file_id: int, _: User = Depends(usuario_atual), db: Session = Depends(get_db)
):
    registro = db.get(StoredFile, file_id)
    if registro is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Arquivo não encontrado.")
    return registro


@router.get("/files/{file_id}/download")
def baixar_arquivo(
    file_id: int,
    _: User = Depends(usuario_atual),
    db: Session = Depends(get_db),
    storage: FileStorage = Depends(obter_storage),
):
    registro = db.get(StoredFile, file_id)
    if registro is None or not storage.exists(registro.storage_key):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Arquivo não encontrado.")
    # Sempre como anexo e tipo genérico: um HTML enviado nunca é executado no navegador.
    return StreamingResponse(
        storage.open(registro.storage_key),
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(registro.filename)}",
            "Content-Length": str(registro.size),
            "X-Content-Type-Options": "nosniff",
        },
    )
