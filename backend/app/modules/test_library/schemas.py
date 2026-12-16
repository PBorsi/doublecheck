from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Criticidade = Literal["critica", "alta", "media", "baixa"]
TipoExecucao = Literal["manual", "automatizado", "parcial"]
PapelArquivo = Literal["entrada", "referencia", "apoio"]
TipoTeste = Literal["padrao", "especifico"]


class Passo(BaseModel):
    action: str = Field(min_length=1, max_length=2000)
    data: str = Field(default="", max_length=2000)
    expected: str = Field(default="", max_length=2000)


class ArquivoRef(BaseModel):
    file_id: int
    role: PapelArquivo


class TesteIn(BaseModel):
    """Estado completo do teste. Serve para criar e para atualizar."""

    module_id: int | None = None
    category_id: int | None = None
    execution_type: TipoExecucao = "manual"
    kind: TipoTeste = "padrao"
    active: bool = True

    name: str = Field(max_length=200)
    description: str = Field(default="", max_length=10000)
    objective: str = Field(default="", max_length=10000)
    preconditions: str = Field(default="", max_length=10000)
    steps: list[Passo] = Field(default_factory=list, max_length=200)
    expected_result: str = Field(default="", max_length=10000)
    expected_evidence: str = Field(default="", max_length=10000)
    criticality: Criticidade = "media"
    est_minutes: int | None = Field(default=None, ge=0, le=10000)
    files: list[ArquivoRef] = Field(default_factory=list, max_length=50)
    change_note: str = Field(default="", max_length=2000)

    @field_validator("name")
    @classmethod
    def _nome(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("O nome não pode ficar vazio.")
        return v


class ArquivoOut(BaseModel):
    file_id: int
    filename: str
    size: int
    role: str


class VersaoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    version_no: int
    name: str
    description: str
    objective: str
    preconditions: str
    steps: list[Passo]
    expected_result: str
    expected_evidence: str
    criticality: str
    est_minutes: int | None
    change_note: str
    created_by: int
    created_at: datetime
    files: list[ArquivoOut] = []


class TesteOut(BaseModel):
    id: int
    product_id: int
    module_id: int | None
    category_id: int | None
    execution_type: str
    kind: str
    active: bool
    version: VersaoOut


class TesteResumo(BaseModel):
    id: int
    name: str
    module_id: int | None
    category_id: int | None
    execution_type: str
    kind: str
    criticality: str
    est_minutes: int | None
    version_no: int
    active: bool


class VersaoResumo(BaseModel):
    version_no: int
    name: str
    change_note: str
    created_by: int
    created_at: datetime
