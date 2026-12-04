"""
app/routes/internships.py — Gestão de estágios e fluxo de aprovação
"""
from datetime import date
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt

from app import db
from app.models import (
    Internship, InternshipHistory, User, Company, Institution,
    InternshipStatus, utcnow
)
from app.auth.decorators import roles_required
from app.services.audit_service import log_action
from app.services.notification_service import send_notification
from app.services.signature_service import generate_commitment_term

internships_bp = Blueprint("internships", __name__)


def _add_history(internship_id, event, actor_id=None, details=None):
    h = InternshipHistory(
        internship_id=internship_id,
        actor_id=actor_id,
        event=event,
        details=details,
    )
    db.session.add(h)


@internships_bp.get("/")
@jwt_required()
def list_internships():
    """Lista estágios. Aluno vê os seus; empresa/escola veem os vinculados; admin vê todos."""
    claims = get_jwt()
    role = claims.get("role")
    user_id = get_jwt_identity()
    page = int(request.args.get("page", 1))
    per_page = min(int(request.args.get("per_page", 20)), 100)
    status_filter = request.args.get("status")

    query = Internship.query
    if role == "student":
        query = query.filter_by(student_id=user_id)
    elif role == "company":
        user = User.query.get(user_id)
        company = Company.query.filter_by(responsible_user_id=user_id).first()
        if company:
            query = query.filter_by(company_id=company.id)
        else:
            return jsonify({"internships": [], "total": 0}), 200
    elif role == "school":
        from app.models import SchoolResponsible
        resp = SchoolResponsible.query.filter_by(user_id=user_id).first()
        if resp:
            query = query.filter_by(institution_id=resp.institution_id)
        else:
            return jsonify({"internships": [], "total": 0}), 200

    if status_filter:
        query = query.filter_by(status=status_filter)

    pagination = query.order_by(Internship.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False)

    result = []
    for i in pagination.items:
        d = i.to_dict()
        d["student_name"] = i.student.name if i.student else None
        d["company_name"] = i.company.corporate_name if i.company else None
        d["institution_name"] = i.institution.name if i.institution else None
        result.append(d)

    return jsonify({"internships": result, "total": pagination.total, "page": page}), 200


@internships_bp.post("/")
@jwt_required()
@roles_required("student", "admin")
def create_internship():
    """Aluno cria um novo estágio (status=pending)."""
    data = request.get_json(force=True) or {}
    user_id = get_jwt_identity()
    required = ["company_id", "institution_id", "start_date", "end_date", "weekly_hours"]
    for f in required:
        if not data.get(f):
            return jsonify({"error": f"Campo obrigatório: {f}"}), 422

    try:
        start = date.fromisoformat(data["start_date"])
        end = date.fromisoformat(data["end_date"])
    except ValueError:
        return jsonify({"error": "Formato de data inválido (YYYY-MM-DD)."}), 422

    if end <= start:
        return jsonify({"error": "Data de término deve ser posterior à de início."}), 422

    Company.query.get_or_404(data["company_id"], description="Empresa não encontrada.")
    Institution.query.get_or_404(data["institution_id"], description="Instituição não encontrada.")

    weeks = (end - start).days / 7
    total_hours = int(weeks * int(data["weekly_hours"]))

    internship = Internship(
        student_id=user_id,
        company_id=data["company_id"],
        institution_id=data["institution_id"],
        start_date=start,
        end_date=end,
        weekly_hours=int(data["weekly_hours"]),
        total_hours=total_hours,
        sector=data.get("sector"),
        supervisor_name=data.get("supervisor_name"),
        supervisor_cpf=data.get("supervisor_cpf"),
        supervisor_role=data.get("supervisor_role"),
        observations=data.get("observations"),
        status=InternshipStatus.PENDING,
    )
    db.session.add(internship)
    db.session.flush()

    _add_history(internship.id, "Estágio criado pelo aluno.", actor_id=user_id)
    db.session.commit()

    log_action("CREATE_INTERNSHIP", user_id=user_id,
               resource="Internship", resource_id=internship.id)
    return jsonify({"internship": internship.to_dict()}), 201


@internships_bp.get("/<string:internship_id>")
@jwt_required()
def get_internship(internship_id):
    internship = Internship.query.get_or_404(internship_id)
    data = internship.to_dict()
    data["student"] = internship.student.to_dict() if internship.student else None
    data["company"] = internship.company.to_dict() if internship.company else None
    data["institution"] = internship.institution.to_dict() if internship.institution else None
    data["history"] = [h.to_dict() for h in internship.history]
    return jsonify({"internship": data}), 200


@internships_bp.post("/<string:internship_id>/approve")
@jwt_required()
@roles_required("company", "school", "admin")
def approve_internship(internship_id):
    """
    Empresa ou escola aprova o estágio.
    Fluxo: pending → under_review (empresa) → approved (escola) → active
    """
    claims = get_jwt()
    role = claims.get("role")
    user_id = get_jwt_identity()
    data = request.get_json(force=True) or {}
    notes = data.get("notes", "")

    internship = Internship.query.get_or_404(internship_id)

    if role == "company" or (role == "admin" and data.get("as") == "company"):
        if internship.status not in (InternshipStatus.PENDING, InternshipStatus.UNDER_REVIEW):
            return jsonify({"error": "Estágio não está aguardando aprovação da empresa."}), 409
        internship.status = InternshipStatus.UNDER_REVIEW
        internship.company_approved_at = utcnow()
        internship.company_approved_by = user_id
        _add_history(internship_id, "Empresa aprovou o estágio.",
                     actor_id=user_id, details=notes)
        send_notification(
            internship.student_id,
            "Estágio aprovado pela empresa ✅",
            "Seu estágio foi aprovado pela empresa. Aguardando aprovação da escola.",
            "internship_approved", internship_id
        )

    elif role == "school" or (role == "admin" and data.get("as") == "school"):
        if internship.status != InternshipStatus.UNDER_REVIEW:
            return jsonify({"error": "Estágio aguarda aprovação da empresa antes da escola."}), 409
        internship.status = InternshipStatus.ACTIVE
        internship.school_approved_at = utcnow()
        internship.school_approved_by = user_id
        _add_history(internship_id, "Escola aprovou o estágio. Estágio ativado.",
                     actor_id=user_id, details=notes)
        send_notification(
            internship.student_id,
            "Estágio aprovado e ativo 🎉",
            "Seu estágio foi aprovado pela escola e está ativo.",
            "internship_active", internship_id
        )
        # Gera Termo de Compromisso automaticamente
        try:
            generate_commitment_term(internship_id, actor_id=user_id)
        except Exception as e:
            db.session.rollback()
            return jsonify({"error": f"Erro ao gerar Termo de Compromisso: {str(e)}"}), 500

    db.session.commit()
    log_action("APPROVE_INTERNSHIP", user_id=user_id,
               resource="Internship", resource_id=internship_id,
               details=f"Por: {role}")
    return jsonify({"internship": internship.to_dict()}), 200


@internships_bp.post("/<string:internship_id>/reject")
@jwt_required()
@roles_required("company", "school", "admin")
def reject_internship(internship_id):
    """Rejeita o estágio."""
    user_id = get_jwt_identity()
    claims = get_jwt()
    data = request.get_json(force=True) or {}
    notes = data.get("notes", "Nenhuma observação.")

    internship = Internship.query.get_or_404(internship_id)
    internship.status = InternshipStatus.REJECTED
    internship.observations = notes
    _add_history(internship_id, "Estágio rejeitado.", actor_id=user_id, details=notes)

    send_notification(
        internship.student_id,
        "Estágio rejeitado ❌",
        f"Seu estágio foi rejeitado. Motivo: {notes}",
        "internship_rejected", internship_id
    )
    db.session.commit()
    log_action("REJECT_INTERNSHIP", user_id=user_id,
               resource="Internship", resource_id=internship_id)
    return jsonify({"internship": internship.to_dict()}), 200


@internships_bp.get("/<string:internship_id>/history")
@jwt_required()
def get_history(internship_id):
    """Linha do tempo completa do estágio."""
    Internship.query.get_or_404(internship_id)
    history = (InternshipHistory.query
               .filter_by(internship_id=internship_id)
               .order_by(InternshipHistory.created_at)
               .all())
    return jsonify({"history": [h.to_dict() for h in history]}), 200


@internships_bp.get("/pending")
@jwt_required()
def pending_internships():
    """Estágios aguardando aprovação (empresa ou escola)."""
    claims = get_jwt()
    role = claims.get("role")
    user_id = get_jwt_identity()

    if role == "company":
        company = Company.query.filter_by(responsible_user_id=user_id).first()
        if not company:
            return jsonify({"internships": []}), 200
        internships = Internship.query.filter_by(
            company_id=company.id, status=InternshipStatus.PENDING).all()
    elif role == "school":
        from app.models import SchoolResponsible
        resp = SchoolResponsible.query.filter_by(user_id=user_id).first()
        if not resp:
            return jsonify({"internships": []}), 200
        internships = Internship.query.filter_by(
            institution_id=resp.institution_id,
            status=InternshipStatus.UNDER_REVIEW).all()
    else:
        internships = Internship.query.filter(
            Internship.status.in_([InternshipStatus.PENDING,
                                   InternshipStatus.UNDER_REVIEW])).all()

    result = []
    for i in internships:
        d = i.to_dict()
        d["student_name"] = i.student.name if i.student else None
        d["student_identifier"] = i.student.identifier if i.student else None
        d["student_email"] = i.student.email if i.student else None
        d["company_name"] = i.company.corporate_name if i.company else None
        d["institution_name"] = i.institution.name if i.institution else None
        result.append(d)

    return jsonify({"internships": result}), 200
