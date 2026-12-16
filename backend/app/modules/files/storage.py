"""Armazenamento de arquivos atrás de uma interface.

O restante do sistema só conhece `FileStorage`. Para trocar o disco local por S3,
basta criar outra implementação e mudar `obter_storage`.
"""

import hashlib
import os
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO, Protocol

from app.core.config import get_settings

_TAMANHO_BLOCO = 1024 * 1024


class TamanhoExcedido(Exception):
    pass


class FileStorage(Protocol):
    def save(self, key: str, origem: BinaryIO, max_bytes: int) -> tuple[int, str]:
        """Grava o conteúdo e devolve (tamanho em bytes, SHA-256 hex).
        Levanta TamanhoExcedido, sem deixar arquivo parcial, se passar de max_bytes."""

    def open(self, key: str) -> Iterator[bytes]: ...

    def exists(self, key: str) -> bool: ...

    def delete(self, key: str) -> None: ...


def nova_chave() -> str:
    """Chave gerada pelo servidor. O nome enviado pelo usuário nunca vira caminho."""
    agora = datetime.now(timezone.utc)
    return f"{agora:%Y}/{agora:%m}/{os.urandom(16).hex()}"


class LocalFileStorage:
    def __init__(self, raiz: Path):
        self._raiz = Path(raiz).resolve()

    def _caminho(self, key: str) -> Path:
        caminho = (self._raiz / key).resolve()
        if not caminho.is_relative_to(self._raiz):
            raise ValueError("Chave de arquivo inválida.")
        return caminho

    def save(self, key: str, origem: BinaryIO, max_bytes: int) -> tuple[int, str]:
        caminho = self._caminho(key)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        sha = hashlib.sha256()
        total = 0
        try:
            with open(caminho, "wb") as destino:
                while bloco := origem.read(_TAMANHO_BLOCO):
                    total += len(bloco)
                    if total > max_bytes:
                        raise TamanhoExcedido()
                    sha.update(bloco)
                    destino.write(bloco)
        except BaseException:
            caminho.unlink(missing_ok=True)
            raise
        return total, sha.hexdigest()

    def open(self, key: str) -> Iterator[bytes]:
        with open(self._caminho(key), "rb") as f:
            while bloco := f.read(_TAMANHO_BLOCO):
                yield bloco

    def exists(self, key: str) -> bool:
        return self._caminho(key).is_file()

    def delete(self, key: str) -> None:
        self._caminho(key).unlink(missing_ok=True)


def obter_storage() -> FileStorage:
    return LocalFileStorage(get_settings().storage_dir)
