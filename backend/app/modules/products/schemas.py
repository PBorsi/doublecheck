from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

TipoAmbiente = Literal["desenvolvimento", "homologacao", "producao"]


def _nome_limpo(valor: str) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("O nome não pode ficar vazio.")
    return valor


class _Nome(BaseModel):
    name: str = Field(max_length=120)

    @field_validator("name")
    @classmethod
    def _validar_nome(cls, v: str) -> str:
        return _nome_limpo(v)


class ProductCreate(_Nome):
    description: str = Field(default="", max_length=5000)
    settings: dict = Field(default_factory=dict)


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    description: str | None = Field(default=None, max_length=5000)
    settings: dict | None = None
    active: bool | None = None

    @field_validator("name")
    @classmethod
    def _validar_nome(cls, v: str | None) -> str | None:
        return None if v is None else _nome_limpo(v)


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    settings: dict
    active: bool
    created_at: datetime


class EnvironmentCreate(BaseModel):
    name: str = Field(max_length=80)
    type: TipoAmbiente
    url: str = Field(default="", max_length=500)

    @field_validator("name")
    @classmethod
    def _validar_nome(cls, v: str) -> str:
        return _nome_limpo(v)


class EnvironmentUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=80)
    type: TipoAmbiente | None = None
    url: str | None = Field(default=None, max_length=500)

    @field_validator("name")
    @classmethod
    def _validar_nome(cls, v: str | None) -> str | None:
        return None if v is None else _nome_limpo(v)


class EnvironmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    name: str
    type: str
    url: str


class NomeCreate(_Nome):
    pass


class NomeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    name: str
