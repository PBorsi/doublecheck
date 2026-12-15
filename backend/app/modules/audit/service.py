from sqlalchemy.orm import Session

from app.modules.audit.models import AuditLog


def registrar(
    db: Session,
    *,
    entity: str,
    entity_id: int | None,
    action: str,
    actor_id: int | None,
    diff: dict | None = None,
) -> None:
    """Adiciona um registro de auditoria à sessão. O commit fica a cargo do chamador,
    para que a auditoria seja gravada na mesma transação da alteração."""
    db.add(
        AuditLog(
            entity=entity,
            entity_id=entity_id,
            action=action,
            actor_id=actor_id,
            diff=diff,
        )
    )
