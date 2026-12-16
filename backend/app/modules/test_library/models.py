from datetime import datetime, timezone

from sqlalchemy import (
    JSON, Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, event,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def _agora() -> datetime:
    return datetime.now(timezone.utc)


class TestCase(Base):
    """Identidade do teste e sua classificação. O conteúdo fica nas versões."""

    __tablename__ = "test_cases"
    __test__ = False

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    module_id: Mapped[int | None] = mapped_column(ForeignKey("product_modules.id"))
    category_id: Mapped[int | None] = mapped_column(ForeignKey("test_categories.id"))
    execution_type: Mapped[str] = mapped_column(String(20), default="manual")
    # padrao = regressão reutilizável; especifico = criado para validar demandas de um deploy
    kind: Mapped[str] = mapped_column(String(12), default="padrao", server_default="padrao")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora)


class TestCaseVersion(Base):
    """Versão imutável do conteúdo de um teste. Nunca recebe UPDATE nem DELETE."""

    __tablename__ = "test_case_versions"
    __table_args__ = (UniqueConstraint("test_case_id", "version_no"),)
    __test__ = False

    id: Mapped[int] = mapped_column(primary_key=True)
    test_case_id: Mapped[int] = mapped_column(ForeignKey("test_cases.id"), index=True)
    version_no: Mapped[int] = mapped_column(Integer)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    objective: Mapped[str] = mapped_column(Text, default="")
    preconditions: Mapped[str] = mapped_column(Text, default="")
    steps: Mapped[list] = mapped_column(JSON, default=list)
    expected_result: Mapped[str] = mapped_column(Text, default="")
    expected_evidence: Mapped[str] = mapped_column(Text, default="")
    criticality: Mapped[str] = mapped_column(String(10))
    est_minutes: Mapped[int | None] = mapped_column(Integer)
    change_note: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora)


class TestCaseVersionFile(Base):
    __tablename__ = "test_case_version_files"
    __test__ = False

    version_id: Mapped[int] = mapped_column(ForeignKey("test_case_versions.id"), primary_key=True)
    file_id: Mapped[int] = mapped_column(ForeignKey("files.id"), primary_key=True)
    role: Mapped[str] = mapped_column(String(20))


@event.listens_for(TestCaseVersion, "before_update")
def _bloquear_update(mapper, connection, target):
    raise RuntimeError("Versões de teste são imutáveis. Crie uma nova versão.")


@event.listens_for(TestCaseVersion, "before_delete")
def _bloquear_delete(mapper, connection, target):
    raise RuntimeError("Versões de teste são imutáveis e não podem ser removidas.")
