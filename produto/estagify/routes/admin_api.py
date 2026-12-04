"""
app/routes/admin_api.py — Endpoints administrativos (logs, dashboard, pendências)
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app import db
from app.models import (
    AuditLog, User, Internship, Report, Signature,
    InternshipStatus, ReportStatus
)
from app.auth.decorators import admin_required

admin_api_bp = Blueprint("admin_api", __name__)


@admin_api_bp.get("/dashboard")
@jwt_required()
@admin_required
def dashboard():
    """Resumo geral do sistema para o painel admin."""
    return jsonify({
        "users": {
            "total": User.query.count(),
            "students": User.query.filter_by(role="student").count(),
            "companies": User.query.filter_by(role="company").count(),
            "schools": User.query.filter_by(role="school").count(),
        },
        "internships": {
            "total": Internship.query.count(),
            "active": Internship.query.filter_by(status=InternshipStatus.ACTIVE).count(),
            "pending": Internship.query.filter_by(status=InternshipStatus.PENDING).count(),
            "completed": Internship.query.filter_by(status=InternshipStatus.COMPLETED).count(),
        },
        "reports": {
            "total": Report.query.count(),
            "draft": Report.query.filter_by(status=ReportStatus.DRAFT).count(),
            "pending_company": Report.query.filter_by(status=ReportStatus.SENT).count(),
            "pending_school": Report.query.filter_by(
                status=ReportStatus.COMPANY_APPROVED).count(),
            "signed": Report.query.filter_by(status=ReportStatus.SIGNED).count(),
        },
        "signatures": {
            "total": Signature.query.count(),
            "signed": Signature.query.filter_by(status="signed").count(),
        },
    }), 200


@admin_api_bp.get("/logs")
@jwt_required()
@admin_required
def list_logs():
    """Lista o log de auditoria completo."""
    page = int(request.args.get("page", 1))
    per_page = min(int(request.args.get("per_page", 50)), 200)
    action_f = request.args.get("action")
    user_f = request.args.get("user_id")

    query = AuditLog.query
    if action_f:
        query = query.filter(AuditLog.action.like(f"%{action_f}%"))
    if user_f:
        query = query.filter_by(user_id=user_f)

    pagination = query.order_by(AuditLog.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False)

    return jsonify({
        "logs": [l.to_dict() for l in pagination.items],
        "total": pagination.total,
        "page": page,
        "pages": pagination.pages,
    }), 200


@admin_api_bp.get("/pending")
@jwt_required()
@admin_required
def all_pending():
    """Visão global de todas as pendências do sistema."""
    pending_internships = Internship.query.filter(
        Internship.status.in_([
            InternshipStatus.PENDING, InternshipStatus.UNDER_REVIEW
        ])
    ).all()

    pending_reports = Report.query.filter(
        Report.status.in_([
            ReportStatus.SENT, ReportStatus.COMPANY_APPROVED
        ])
    ).all()

    return jsonify({
        "pending_internships": [
            {**i.to_dict(),
             "student_name": i.student.name if i.student else None,
             "pending_with": "company" if i.status == InternshipStatus.PENDING else "school"}
            for i in pending_internships
        ],
        "pending_reports": [
            {**r.to_dict(),
             "student_name": r.student.name if r.student else None}
            for r in pending_reports
        ],
    }), 200
