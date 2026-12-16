from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

RESULTADOS = (
    "nao_executado", "aprovado", "aprovado_com_ressalvas", "reprovado", "bloqueado",
)


class Execution(Base):
    """Item do checklist de um deploy: uma versão de teste a ser executada naquele deploy.

    A coluna `test_case_version_id` fixa a versão do teste usada, para que edições
    futuras da biblioteca não alterem o histórico.
    """

    __tablename__ = "executions"
    __table_args__ = (UniqueConstraint("deploy_id", "test_case_version_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    deploy_id: Mapped[int] = mapped_column(ForeignKey("deploys.id"), index=True)
    test_case_version_id: Mapped[int] = mapped_column(ForeignKey("test_case_versions.id"))
    scope: Mapped[str] = mapped_column(String(12))  # padrao | especifico
    result: Mapped[str] = mapped_column(String(24), default="nao_executado")
    executed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str] = mapped_column(Text, default="")
