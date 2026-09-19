"""
app/services/audit_service.py — Serviço de auditoria e logs
"""
from flask import request
from app import db
from app.models import AuditLog, utcnow


def log_action(
    action: str,
    user_id: str = None,
    resource: str = None,
    resource_id: str = None,
    details: str = None,
    success: bool = True,
):
    """
    Registra qualquer ação importante no log de auditoria.
    Seguro para chamadas sem contexto de request (ex.: tarefas agendadas).
    """
    try:
        ip = None
        ua = None
        if request:
            ip = request.remote_addr
            ua = request.user_agent.string[:300] if request.user_agent else None
    except RuntimeError:
        pass

    entry = AuditLog(
        user_id=user_id,
        action=action,
        resource=resource,
        resource_id=resource_id,
        details=details,
        ip_address=ip,
        user_agent=ua,
        success=success,
    )
    db.session.add(entry)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
