import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.logging import configurar_logging
from app.modules.identity.router import router as identity_router
from app.modules.deploys.router import router as deploys_router
from app.modules.executions.router import router as executions_router
from app.modules.files.router import router as files_router
from app.modules.products.router import router as products_router
from app.modules.test_library.router import router as test_library_router

# Importar os modelos garante que o Alembic e o SQLAlchemy conheçam todas as tabelas.
from app.modules.audit import models as _audit_models  # noqa: F401
from app.modules.identity import models as _identity_models  # noqa: F401
from app.modules.products import models as _products_models  # noqa: F401
from app.modules.files import models as _files_models  # noqa: F401
from app.modules.deploys import models as _deploys_models  # noqa: F401
from app.modules.executions import models as _executions_models  # noqa: F401
from app.modules.test_library import models as _test_library_models  # noqa: F401

configurar_logging()
logger = logging.getLogger(__name__)

app = FastAPI(title="DoubleCheck", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins_list,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def erro_inesperado(request: Request, exc: Exception):
    logger.exception("Erro não tratado em %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500, content={"detail": "Erro interno. Tente novamente."}
    )


@app.get("/api/saude", tags=["Sistema"])
def saude():
    return {"status": "ok"}


app.include_router(identity_router, prefix="/api")
app.include_router(products_router, prefix="/api")
app.include_router(files_router, prefix="/api")
app.include_router(deploys_router, prefix="/api")
app.include_router(executions_router, prefix="/api")
app.include_router(test_library_router, prefix="/api")
