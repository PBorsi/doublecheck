from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

STATUS = (
    "aguardando_validacao", "em_validacao", "aprovado_com_ressalvas", "aprovado", "reprovado",
)
STATUS_DECIDIDOS = ("aprovado_com_ressalvas", "aprovado", "reprovado")


def _agora() -> datetime:
    return datetime.now(timezone.utc)


class Deploy(Base):
    __tablename__ = "deploys"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    environment_id: Mapped[int] = mapped_column(ForeignKey("environments.id"))
    version_label: Mapped[str] = mapped_column(String(80))
    deployed_at: Mapped[datetime] = mapped_column(DateTime)
    responsible_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(24), default="aguardando_validacao")
    decided_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    decision_note: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_agora)


class DeployItem(Base):
    """Demanda relacionada ao deploy. No MVP é digitada à mão; o JIRA preencherá depois."""

    __tablename__ = "deploy_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    deploy_id: Mapped[int] = mapped_column(ForeignKey("deploys.id"), index=True)
    key: Mapped[str] = mapped_column(String(60))
    title: Mapped[str] = mapped_column(String(300), default="")
