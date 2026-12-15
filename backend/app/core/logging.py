import logging
from logging.handlers import RotatingFileHandler

from app.core.config import get_settings


def configurar_logging() -> None:
    settings = get_settings()
    settings.log_dir.mkdir(parents=True, exist_ok=True)
    formato = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")

    raiz = logging.getLogger()
    if any(getattr(h, "_doublecheck", False) for h in raiz.handlers):
        return
    raiz.setLevel(logging.INFO)

    console = logging.StreamHandler()
    arquivo = RotatingFileHandler(
        settings.log_dir / "app.log", maxBytes=5_000_000, backupCount=5, encoding="utf-8"
    )
    for handler in (console, arquivo):
        handler.setFormatter(formato)
        handler._doublecheck = True  # type: ignore[attr-defined]
        raiz.addHandler(handler)
