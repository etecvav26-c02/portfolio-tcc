"""
app/services/notification_service.py — Serviço de notificações internas
"""
from app import db
from app.models import Notification, utcnow


def send_notification(user_id: str, title: str, message: str,
                       notification_type: str = None, related_id: str = None):
    """Cria uma notificação interna para o usuário."""
    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type,
        related_id=related_id,
    )
    db.session.add(notif)
    db.session.flush()  # não comita, deixa o chamador decidir
    return notif


def notify_report_sent(report, student, company_user_id: str):
    send_notification(
        user_id=company_user_id,
        title="Novo relatório aguardando aprovação",
        message=f"O aluno {student.name} enviou um relatório e aguarda sua aprovação.",
        notification_type="report_sent",
        related_id=report.id,
    )


def notify_report_approved_company(report, student_id: str):
    send_notification(
        user_id=student_id,
        title="Relatório aprovado pela empresa ✅",
        message="Seu relatório foi aprovado pela empresa. Aguardando aprovação da escola.",
        notification_type="report_approved",
        related_id=report.id,
    )


def notify_report_rejected(report, student_id: str, notes: str):
    send_notification(
        user_id=student_id,
        title="Revisão solicitada no seu relatório 🔄",
        message=f"Seu relatório precisa de revisão. Observações: {notes or 'Nenhuma observação.'}",
        notification_type="report_rejected",
        related_id=report.id,
    )


def notify_document_signed(internship_id: str, student_id: str):
    send_notification(
        user_id=student_id,
        title="Documento assinado digitalmente 🔏",
        message="Seu documento foi assinado por todas as partes e está disponível para download.",
        notification_type="document_signed",
        related_id=internship_id,
    )
