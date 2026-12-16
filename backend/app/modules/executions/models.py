from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def _agora() -> datetime:
    return datetime.now(timezone.utc)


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


def estado_da_execucao(result: str, started_at: datetime | None) -> str:
    """pendente: nada feito. em_andamento: iniciou (anexo ou observação) sem resultado.
    concluido: tem resultado."""
    if result != "nao_executado":
        return "concluido"
    return "em_andamento" if started_at is not None else "pendente"


class ExecutionAttachment(Base):
    __tablename__ = "execution_attachments"
    __table_args__ = (UniqueConstraint("execution_id", "file_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    execution_id: Mapped[int] = mapped_column(ForeignKey("executions.id"), index=True)
    file_id: Mapped[int] = mapped_column(ForeignKey("files.id"))
    kind: Mapped[str] = mapped_column(String(12))  # evidencia | resultado
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora)


class ExecutionEvent(Base):
    """Histórico de cada mudança de resultado, para nada se perder ao reabrir um teste."""

    __tablename__ = "execution_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    execution_id: Mapped[int] = mapped_column(ForeignKey("executions.id"), index=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    from_result: Mapped[str] = mapped_column(String(24))
    to_result: Mapped[str] = mapped_column(String(24))
    note: Mapped[str] = mapped_column(Text, default="")
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora)
