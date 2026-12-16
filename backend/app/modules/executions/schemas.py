from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.modules.test_library.schemas import VersaoOut

Resultado = Literal[
    "nao_executado", "aprovado", "aprovado_com_ressalvas", "reprovado", "bloqueado"
]
TipoAnexo = Literal["evidencia", "resultado"]


class ResultadoIn(BaseModel):
    result: Resultado
    notes: str = Field(default="", max_length=10000)


class AnexoIn(BaseModel):
    file_id: int
    kind: TipoAnexo


class DeployRef(BaseModel):
    id: int
    product_id: int
    environment_id: int
    version_label: str
    status: str
    locked: bool


class AnexoOut(BaseModel):
    id: int
    kind: str
    file_id: int
    filename: str
    size: int
    created_by: int
    created_at: datetime


class EventoOut(BaseModel):
    actor_id: int
    from_result: str
    to_result: str
    note: str
    at: datetime


class ExecucaoOut(BaseModel):
    id: int
    scope: str
    result: str
    estado: str
    executed_by: int | None
    started_at: datetime | None
    finished_at: datetime | None
    notes: str
    deploy: DeployRef
    test_case_id: int
    test_kind: str
    test: VersaoOut
    attachments: list[AnexoOut]
    events: list[EventoOut]
