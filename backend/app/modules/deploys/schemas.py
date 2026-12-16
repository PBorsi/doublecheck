from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class ItemIn(BaseModel):
    key: str = Field(max_length=60)
    title: str = Field(default="", max_length=300)

    @field_validator("key")
    @classmethod
    def _chave(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("A chave da demanda não pode ficar vazia.")
        return v

    @field_validator("title")
    @classmethod
    def _titulo(cls, v: str) -> str:
        return v.strip()


class _Versao(BaseModel):
    @field_validator("version_label", check_fields=False)
    @classmethod
    def _rotulo(cls, v: str | None) -> str | None:
        if v is None:
            return v
        v = v.strip()
        if not v:
            raise ValueError("A versão não pode ficar vazia.")
        return v


class DeployCreate(_Versao):
    product_id: int
    environment_id: int
    version_label: str = Field(max_length=80)
    deployed_at: datetime
    responsible_id: int | None = None
    description: str = Field(default="", max_length=10000)
    items: list[ItemIn] = Field(default_factory=list, max_length=200)
    test_ids: list[int] = Field(default_factory=list, max_length=500)


class DeployUpdate(_Versao):
    environment_id: int | None = None
    version_label: str | None = Field(default=None, max_length=80)
    deployed_at: datetime | None = None
    responsible_id: int | None = None
    description: str | None = Field(default=None, max_length=10000)
    items: list[ItemIn] | None = Field(default=None, max_length=200)


class ChecklistAdd(BaseModel):
    test_id: int


class ItemOut(BaseModel):
    key: str
    title: str


class ChecklistOut(BaseModel):
    execution_id: int
    test_case_id: int
    name: str
    kind: str
    scope: str
    criticality: str
    version_no: int
    module_id: int | None
    category_id: int | None
    result: str
    estado: str
    executed_by: int | None
    started_at: datetime | None
    finished_at: datetime | None


class DeployResumo(BaseModel):
    id: int
    product_id: int
    environment_id: int
    version_label: str
    deployed_at: datetime
    responsible_id: int
    status: str
    total: int
    executados: int


class DeployOut(BaseModel):
    id: int
    product_id: int
    environment_id: int
    version_label: str
    deployed_at: datetime
    responsible_id: int
    description: str
    status: str
    decided_by: int | None
    decided_at: datetime | None
    decision_note: str
    created_at: datetime
    items: list[ItemOut]
    checklist: list[ChecklistOut]
