"""
app/routes/reports.py — Relatórios de estágio com fluxo de aprovação completo
"""
import os
from datetime import date, datetime
from flask import Blueprint, request, jsonify, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt

from app import db
from app.models import (
    Report, DailyEntry, Internship, InternshipHistory,
    ReportType, ReportStatus, User, SchoolResponsible, utcnow
)
from app.auth.decorators import roles_required
from app.services.audit_service import log_action
from app.services.notification_service import (
    notify_report_sent, notify_report_approved_company,
    notify_report_rejected, send_notification
)
from app.services.signature_service import generate_and_sign_report

reports_bp = Blueprint("reports", __name__)


def _add_internship_history(internship_id, event, actor_id=None, details=None):
    h = InternshipHistory(internship_id=internship_id, actor_id=actor_id,
                          event=event, details=details)
    db.session.add(h)


@reports_bp.get("/")
@jwt_required()
def list_reports():
    """
    Lista relatórios filtrados por papel e estágio.
    ---
    tags: [Relatórios]
    security:
      - Bearer: []
    parameters:
      - in: query
        name: internship_id
        type: string
        description: ID do estágio associado
      - in: query
        name: status
        type: string
        description: Status do relatório (draft, submitted, company_approved, school_approved, etc.)
      - in: query
        name: page
        type: integer
        default: 1
        description: Número da página
    responses:
      200:
        description: Lista paginada de relatórios retornada com sucesso
      401:
        description: Não autenticado ou token inválido
    """
    claims = get_jwt()
    role = claims.get("role")
    user_id = get_jwt_identity()
    internship_id = request.args.get("internship_id")
    status_f = request.args.get("status")
    page = int(request.args.get("page", 1))

    query = Report.query
    if role == "student":
        query = query.filter_by(student_id=user_id)
    elif role == "company":
        from app.models import Company
        company = Company.query.filter_by(responsible_user_id=user_id).first()
        if company:
            internship_ids = [i.id for i in Internship.query.filter_by(company_id=company.id)]
            query = query.filter(Report.internship_id.in_(internship_ids))
    elif role == "school":
        from app.models import SchoolResponsible
        resp = SchoolResponsible.query.filter_by(user_id=user_id).first()
        if resp:
            internship_ids = [i.id for i in Internship.query.filter_by(
                institution_id=resp.institution_id)]
            query = query.filter(Report.internship_id.in_(internship_ids))

    if internship_id:
        query = query.filter_by(internship_id=internship_id)
    if status_f:
        query = query.filter_by(status=status_f)

    pagination = query.order_by(Report.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False)

    result = []
    for r in pagination.items:
        d = r.to_dict()
        d["student_name"] = r.student.name if r.student else None
        d["student_identifier"] = r.student.identifier if r.student else None
        d["company_name"] = (
            r.internship.company.trade_name or r.internship.company.corporate_name
            if (r.internship and r.internship.company)
            else None
        )
        result.append(d)

    return jsonify({"reports": result, "total": pagination.total, "page": page}), 200


@reports_bp.post("/")
@jwt_required()
@roles_required("student", "admin")
def create_report():
    """Aluno cria um rascunho de relatório."""
    data = request.get_json(force=True) or {}
    user_id = get_jwt_identity()

    required = ["internship_id", "report_type"]
    for f in required:
        if not data.get(f):
            return jsonify({"error": f"Campo obrigatório: {f}"}), 422

    if data["report_type"] not in (ReportType.INITIAL, ReportType.PARTIAL, ReportType.FINAL, ReportType.SINGLE):
        return jsonify({"error": "Tipo inválido. Use: initial, partial, final, single"}), 422

    internship = Internship.query.get_or_404(data["internship_id"])

    report = Report(
        internship_id=internship.id,
        student_id=user_id,
        report_type=data["report_type"],
        status=ReportStatus.DRAFT,
        period_start=date.fromisoformat(data["period_start"]) if data.get("period_start") else None,
        period_end=date.fromisoformat(data["period_end"]) if data.get("period_end") else None,
        observations=data.get("observations"),
        objectives=data.get("objectives"),
        planned_activities=data.get("planned_activities"),
        activities_summary=data.get("activities_summary"),
        evaluation=data.get("evaluation"),
        final_considerations=data.get("final_considerations"),
        pending_with="student",
    )
    db.session.add(report)
    db.session.flush()

    # Entradas diárias (apenas relatório parcial)
    def _parse_time(t):
        if not t:
            return None
        if isinstance(t, str):
            from datetime import time as dt_time
            parts = t.split(":")
            return dt_time(int(parts[0]), int(parts[1]))
        return t

    for entry in data.get("daily_entries", []):
        de = DailyEntry(
            report_id=report.id,
            entry_date=date.fromisoformat(entry["entry_date"]),
            entry_time=_parse_time(entry.get("entry_time")),
            exit_time=_parse_time(entry.get("exit_time")),
            hours_worked=entry.get("hours_worked"),
            activities=entry.get("activities", ""),
            equipment_contact=entry.get("equipment_contact"),
        )
        db.session.add(de)

    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"Erro ao salvar relatório: {str(e)}"}), 500
    log_action("CREATE_REPORT", user_id=user_id,
               resource="Report", resource_id=report.id)
    return jsonify({"report": report.to_dict()}), 201


@reports_bp.get("/<string:report_id>")
@jwt_required()
def get_report(report_id):
    claims = get_jwt()
    role = claims.get("role")
    user_id = get_jwt_identity()
    report = Report.query.get_or_404(report_id)

    # Controle de Acesso por Objeto (Prevenção BOLA / IDOR)
    if role == "student" and report.student_id != user_id:
        return jsonify({"error": "Acesso negado a este relatório."}), 403
    elif role == "company":
        from app.models import Company
        company = Company.query.filter_by(responsible_user_id=user_id).first()
        if not company or report.internship.company_id != company.id:
            return jsonify({"error": "Acesso negado. Empresa não vinculada a este estágio."}), 403
    elif role == "school":
        from app.models import SchoolResponsible
        resp = SchoolResponsible.query.filter_by(user_id=user_id).first()
        if resp and report.internship.institution_id != resp.institution_id:
            return jsonify({"error": "Acesso negado. Instituição não vinculada a este estágio."}), 403

    data = report.to_dict()
    data["daily_entries"] = [e.to_dict() for e in report.daily_entries]
    data["student"] = report.student.to_dict() if report.student else None
    data["signature"] = report.signature.to_dict() if report.signature else None
    return jsonify({"report": data}), 200


@reports_bp.patch("/<string:report_id>")
@jwt_required()
@roles_required("student", "admin")
def update_report(report_id):
    """Atualiza rascunho."""
    claims = get_jwt()
    role = claims.get("role")
    user_id = get_jwt_identity()
    report = Report.query.get_or_404(report_id)

    # Prevenção BOLA / IDOR
    if role == "student" and report.student_id != user_id:
        return jsonify({"error": "Você só pode editar seus próprios relatórios."}), 403

    if report.status not in (ReportStatus.DRAFT, ReportStatus.COMPANY_REJECTED,
                              ReportStatus.SCHOOL_REJECTED):
        return jsonify({"error": "Relatório não pode ser editado no status atual."}), 409

    data = request.get_json(force=True) or {}
    editable = ["observations", "objectives", "planned_activities",
                "activities_summary", "evaluation", "final_considerations",
                "period_start", "period_end"]
    for f in editable:
        if f in data:
            if f in ("period_start", "period_end") and data[f]:
                setattr(report, f, date.fromisoformat(data[f]))
            else:
                setattr(report, f, data[f])

    # Atualiza entradas diárias (substitui)
    def _parse_time(t):
        if not t:
            return None
        if isinstance(t, str):
            from datetime import time as dt_time
            parts = t.split(":")
            return dt_time(int(parts[0]), int(parts[1]))
        return t

    if "daily_entries" in data:
        DailyEntry.query.filter_by(report_id=report.id).delete()
        for entry in data["daily_entries"]:
            de = DailyEntry(
                report_id=report.id,
                entry_date=date.fromisoformat(entry["entry_date"]),
                entry_time=_parse_time(entry.get("entry_time")),
                exit_time=_parse_time(entry.get("exit_time")),
                hours_worked=entry.get("hours_worked"),
                activities=entry.get("activities", ""),
                equipment_contact=entry.get("equipment_contact"),
            )
            db.session.add(de)

    db.session.commit()
    return jsonify({"report": report.to_dict()}), 200


@reports_bp.post("/<string:report_id>/submit")
@jwt_required()
@roles_required("student", "admin")
def submit_report(report_id):
    """
    Aluno envia o relatório para aprovação.
    Pendência passa para: company.
    """
    claims = get_jwt()
    role = claims.get("role")
    user_id = get_jwt_identity()
    report = Report.query.get_or_404(report_id)

    # Prevenção BOLA / IDOR
    if role == "student" and report.student_id != user_id:
        return jsonify({"error": "Você só pode enviar seus próprios relatórios."}), 403

    if report.status not in (ReportStatus.DRAFT, ReportStatus.COMPANY_REJECTED,
                              ReportStatus.SCHOOL_REJECTED):
        return jsonify({"error": "Relatório já foi enviado."}), 409

    report.status = ReportStatus.SENT
    report.sent_at = utcnow()
    report.pending_with = "company"

    data = request.get_json(silent=True) or {}
    if data.get("observations"):
        report.observations = data["observations"].strip()
    if data.get("student_name") and report.student:
        report.student.name = data["student_name"].strip()
    if data.get("student_cpf") and report.student:
        report.student.identifier = data["student_cpf"].strip()

    student_label = f" (Assinado por: {report.student.name})" if report.student else ""
    _add_internship_history(
        report.internship_id,
        f"Relatório {report.report_type} assinado digitalmente e enviado pelo aluno{student_label}.",
        actor_id=user_id,
    )

    # Notifica empresa
    company = report.internship.company
    if company and company.responsible_user_id:
        notify_report_sent(report, report.student, company.responsible_user_id)

    db.session.commit()
    log_action("SUBMIT_REPORT", user_id=user_id,
               resource="Report", resource_id=report_id)
    return jsonify({"message": "Relatório enviado.", "report": report.to_dict()}), 200


@reports_bp.post("/<string:report_id>/approve")
@jwt_required()
@roles_required("company", "school", "admin")
def approve_report(report_id):
    """
    Empresa ou escola aprova o relatório.
    Fluxo: sent → company_approved → school_approved → signed (PDF gerado).
    """
    claims = get_jwt()
    role = claims.get("role")
    user_id = get_jwt_identity()
    data = request.get_json(force=True) or {}
    notes = data.get("notes", "")

    report = Report.query.get_or_404(report_id)

    if role == "company" or (role == "admin" and data.get("as") == "company"):
        if role == "company":
            from app.models import Company
            comp = Company.query.filter_by(responsible_user_id=user_id).first()
            if not comp or report.internship.company_id != comp.id:
                return jsonify({"error": "Acesso negado. Apenas a empresa concedente vinculada ao estágio pode aprová-lo."}), 403

        if report.status != ReportStatus.SENT:
            return jsonify({"error": "Relatório não está aguardando aprovação da empresa."}), 409

        # Atualiza dados de identificação do supervisor caso informados
        internship = report.internship
        if data.get("supervisor_name"):
            internship.supervisor_name = data["supervisor_name"].strip()
        if data.get("supervisor_cpf"):
            internship.supervisor_cpf = data["supervisor_cpf"].strip()
        if data.get("supervisor_role"):
            internship.supervisor_role = data["supervisor_role"].strip()

        report.status = ReportStatus.COMPANY_APPROVED
        report.company_approved_at = utcnow()
        report.company_approved_by = user_id
        report.company_notes = notes
        report.pending_with = "school"

        sup_label = f" (Supervisor: {internship.supervisor_name})" if internship.supervisor_name else ""
        _add_internship_history(report.internship_id,
                                f"Empresa aprovou relatório {report.report_type}{sup_label}.",
                                actor_id=user_id, details=notes)
        notify_report_approved_company(report, report.student_id)

        # Notifica escola
        inst = report.internship.institution
        from app.models import SchoolResponsible
        school_resp = SchoolResponsible.query.filter_by(institution_id=inst.id).first()
        if school_resp and school_resp.user_id:
            send_notification(
                school_resp.user_id,
                "Relatório aguardando aprovação da escola 📋",
                f"Um relatório foi aprovado pela empresa e aguarda sua aprovação.",
                "report_company_approved", report_id
            )

    elif role == "school" or (role == "admin" and data.get("as") == "school"):
        if role == "school":
            from app.models import SchoolResponsible
            school_resp = SchoolResponsible.query.filter_by(user_id=user_id).first()
            if school_resp and report.internship.institution_id != school_resp.institution_id:
                return jsonify({"error": "Acesso negado. Apenas a instituição de ensino vinculada pode homologar este relatório."}), 403

        if report.status != ReportStatus.COMPANY_APPROVED:
            return jsonify({"error": "Relatório aguarda aprovação da empresa primeiro."}), 409

        # Atualiza dados do responsável escolar caso informados
        from app.models import SchoolResponsible
        inst = report.internship.institution
        school_resp = SchoolResponsible.query.filter_by(institution_id=inst.id).first()
        if school_resp:
            if data.get("school_responsible_name"):
                school_resp.name = data["school_responsible_name"].strip()
            if data.get("school_responsible_cpf"):
                school_resp.identifier = data["school_responsible_cpf"].strip()

        report.status = ReportStatus.SCHOOL_APPROVED
        report.school_approved_at = utcnow()
        report.school_approved_by = user_id
        report.school_notes = notes
        report.pending_with = None

        _add_internship_history(report.internship_id,
                                f"Escola homologou relatório {report.report_type}. Gerando certificação digital...",
                                actor_id=user_id, details=notes)

        # Gera PDF + assina criptograficamente
        db.session.commit()
        try:
            sig = generate_and_sign_report(report_id, actor_id=user_id)
            report.status = ReportStatus.SIGNED
            _add_internship_history(report.internship_id,
                                    f"Relatório {report.report_type} certificado e assinado digitalmente.",
                                    actor_id=user_id,
                                    details=f"Código: {sig.document_code}")
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return jsonify({"error": f"Erro ao gerar/assinar PDF: {str(e)}"}), 500

    db.session.commit()
    log_action("APPROVE_REPORT", user_id=user_id,
               resource="Report", resource_id=report_id, details=f"Por: {role}")
    return jsonify({"report": report.to_dict()}), 200


@reports_bp.post("/<string:report_id>/reject")
@jwt_required()
@roles_required("company", "school", "admin")
def reject_report(report_id):
    """Empresa ou escola rejeita e solicita revisão."""
    claims = get_jwt()
    role = claims.get("role")
    user_id = get_jwt_identity()
    data = request.get_json(force=True) or {}
    notes = data.get("notes", "Nenhuma observação.")

    report = Report.query.get_or_404(report_id)

    # Prevenção BOLA / IDOR
    if role == "company":
        from app.models import Company
        comp = Company.query.filter_by(responsible_user_id=user_id).first()
        if not comp or report.internship.company_id != comp.id:
            return jsonify({"error": "Acesso negado. Apenas a empresa concedente vinculada ao estágio pode rejeitá-lo."}), 403
    elif role == "school":
        from app.models import SchoolResponsible
        school_resp = SchoolResponsible.query.filter_by(user_id=user_id).first()
        if school_resp and report.internship.institution_id != school_resp.institution_id:
            return jsonify({"error": "Acesso negado. Apenas a instituição vinculada pode rejeitar este relatório."}), 403

    if report.status not in (ReportStatus.SENT, ReportStatus.COMPANY_APPROVED):
        return jsonify({"error": "Relatório não pode ser rejeitado no status atual."}), 409

    if role == "company":
        report.status = ReportStatus.COMPANY_REJECTED
        report.company_notes = notes
    else:
        report.status = ReportStatus.SCHOOL_REJECTED
        report.school_notes = notes

    report.pending_with = "student"
    _add_internship_history(report.internship_id,
                            f"Revisão solicitada por {role}.",
                            actor_id=user_id, details=notes)
    notify_report_rejected(report, report.student_id, notes)
    db.session.commit()
    log_action("REJECT_REPORT", user_id=user_id,
               resource="Report", resource_id=report_id)
    return jsonify({"report": report.to_dict()}), 200


@reports_bp.get("/<string:report_id>/pdf")
@jwt_required()
def download_pdf(report_id):
    """Retorna o PDF gerado para o relatório (assinado ou para visualização/revisão)."""
    from app.services.signature_service import resolve_pdf_path
    claims = get_jwt()
    role = claims.get("role")
    user_id = get_jwt_identity()
    report = Report.query.get_or_404(report_id)

    # Controle de Acesso por Objeto ao PDF (Prevenção BOLA / IDOR)
    if role == "student" and report.student_id != user_id:
        return jsonify({"error": "Acesso não autorizado ao PDF deste relatório."}), 403
    elif role == "company":
        from app.models import Company
        comp = Company.query.filter_by(responsible_user_id=user_id).first()
        if not comp or report.internship.company_id != comp.id:
            return jsonify({"error": "Acesso não autorizado ao PDF deste relatório."}), 403
    elif role == "school":
        from app.models import SchoolResponsible
        school_resp = SchoolResponsible.query.filter_by(user_id=user_id).first()
        if school_resp and report.internship.institution_id != school_resp.institution_id:
            return jsonify({"error": "Acesso não autorizado ao PDF deste relatório."}), 403

    pdf_file = None

    # Se o relatório já foi homologado ou assinado, prioriza SEMPRE o PDF assinado oficial
    if report.status in (ReportStatus.SCHOOL_APPROVED, ReportStatus.SIGNED):
        if report.signature and report.signature.pdf_path:
            p = resolve_pdf_path(report.signature.pdf_path)
            if p and os.path.exists(p):
                pdf_file = p
        if not pdf_file and report.pdf_path:
            p = resolve_pdf_path(report.pdf_path)
            if p and os.path.exists(p):
                pdf_file = p
        if not pdf_file:
            try:
                sig = generate_and_sign_report(report_id)
                report.pdf_path = sig.pdf_path
                db.session.commit()
                pdf_file = sig.pdf_path
            except Exception as e:
                return jsonify({"error": f"Não foi possível gerar o PDF assinado: {str(e)}"}), 500
    else:
        # Se tem prévia ou rascunho
        if report.pdf_path:
            p = resolve_pdf_path(report.pdf_path)
            if p and os.path.exists(p):
                pdf_file = p
        if not pdf_file:
            try:
                from app.services.signature_service import generate_report_preview_pdf
                pdf_file = generate_report_preview_pdf(report_id)
            except Exception as e:
                return jsonify({"error": f"Não foi possível gerar a visualização do relatório: {str(e)}"}), 500

    if not pdf_file or not os.path.exists(pdf_file):
        return jsonify({"error": "Arquivo PDF não encontrado."}), 404

    as_attachment = request.args.get("view") != "inline"
    return send_file(
        pdf_file,
        mimetype="application/pdf",
        as_attachment=as_attachment,
        download_name=f"relatorio_{report.report_type}_{report.id[:8]}.pdf",
    )


@reports_bp.post("/preview-draft")
@jwt_required()
def preview_draft():
    """Gera prévia oficial do PDF em tempo real com os dados que o aluno preencheu."""
    data = request.get_json(force=True) or {}
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    internship_id = data.get("internship_id")
    if not internship_id:
        return jsonify({"error": "internship_id é obrigatório."}), 422

    internship = Internship.query.get_or_404(internship_id)
    report_type = data.get("report_type", ReportType.PARTIAL)

    school_resp = SchoolResponsible.query.filter_by(
        institution_id=internship.institution_id).first()
    company = internship.company

    def _fmt_date(val):
        if not val:
            return ""
        if isinstance(val, str):
            try:
                d = date.fromisoformat(val)
                return d.strftime("%d/%m/%Y")
            except Exception:
                return val
        if hasattr(val, "strftime"):
            return val.strftime("%d/%m/%Y")
        return str(val)

    daily_entries = data.get("daily_entries", [])
    total_hours = sum(float(e.get("hours_worked") or 0) for e in daily_entries) or internship.total_hours or ""

    pdf_data = {
        "report_id": "PREVIEW",
        "internship_id": internship.id,
        "document_hash": "PREVIEW",
        "student_name": data.get("student_name") or (user.name if user else "Aluno"),
        "student_cpf": data.get("student_cpf") or (user.identifier if user else ""),
        "course": data.get("course") or "Técnico em Informática para Internet",
        "turno": "",
        "last_enrollment_year": "",
        "company_name": company.corporate_name,
        "company_cnpj": company.cnpj,
        "company_address": f"{company.address or ''} — {company.city or ''}/{company.state or ''}",
        "company_phone": company.phone or "",
        "company_email": company.email or "",
        "company_city": company.city or "",
        "company_activity": "",
        "supervisor_name": internship.supervisor_name or "",
        "supervisor_cpf": internship.supervisor_cpf or "",
        "supervisor_role": internship.supervisor_role or "",
        "institution_name": internship.institution.name,
        "institution_cnpj": internship.institution.cnpj,
        "sector": internship.sector or "",
        "start_date": _fmt_date(internship.start_date),
        "end_date": _fmt_date(internship.end_date),
        "weekly_hours": internship.weekly_hours,
        "total_hours": internship.total_hours,
        "period_start": _fmt_date(data.get("period_start")),
        "period_end": _fmt_date(data.get("period_end")),
        "total_period_hours": f"{total_hours:.0f}" if total_hours else "",
        "objectives": data.get("objectives", ""),
        "planned_activities": data.get("planned_activities", ""),
        "activities_text": data.get("objectives", ""),
        "activities_summary": data.get("activities_summary", ""),
        "evaluation": data.get("evaluation", ""),
        "final_considerations": data.get("final_considerations", ""),
        "observations": data.get("observations", ""),
        "school_responsible": school_resp.name if school_resp else "",
        "school_responsible_cpf": school_resp.identifier if school_resp else "",
        "is_preview": True,
        "student_signed": False,
        "company_signed": False,
        "school_signed": False,
        "student_sign_date": "",
        "company_sign_date": "",
        "school_sign_date": "",
        "signed_date": "",
        "daily_entries": daily_entries,
    }

    try:
        from app.services.signature_service import generate_report_preview_from_raw
        path = generate_report_preview_from_raw(pdf_data, report_type)
        return send_file(
            path,
            mimetype="application/pdf",
            as_attachment=False,
            download_name="previa_relatorio.pdf"
        )
    except Exception as e:
        return jsonify({"error": f"Erro ao gerar prévia: {str(e)}"}), 500


@reports_bp.get("/pending")
@jwt_required()
def pending_reports():
    """Relatórios aguardando ação do usuário atual."""
    claims = get_jwt()
    role = claims.get("role")
    user_id = get_jwt_identity()

    if role == "company":
        from app.models import Company
        company = Company.query.filter_by(responsible_user_id=user_id).first()
        if not company:
            return jsonify({"reports": []}), 200
        internship_ids = [i.id for i in Internship.query.filter_by(company_id=company.id)]
        reports = Report.query.filter(
            Report.internship_id.in_(internship_ids),
            Report.status == ReportStatus.SENT
        ).all()
    elif role == "school":
        from app.models import SchoolResponsible
        resp = SchoolResponsible.query.filter_by(user_id=user_id).first()
        if not resp:
            return jsonify({"reports": []}), 200
        internship_ids = [i.id for i in Internship.query.filter_by(
            institution_id=resp.institution_id)]
        reports = Report.query.filter(
            Report.internship_id.in_(internship_ids),
            Report.status == ReportStatus.COMPANY_APPROVED
        ).all()
    elif role == "student":
        reports = Report.query.filter(
            Report.student_id == user_id,
            Report.status.in_([ReportStatus.DRAFT,
                                ReportStatus.COMPANY_REJECTED,
                                ReportStatus.SCHOOL_REJECTED])
        ).all()
    else:
        reports = Report.query.filter(
            Report.status.in_([ReportStatus.SENT, ReportStatus.COMPANY_APPROVED])
        ).all()

    return jsonify({"reports": [r.to_dict() for r in reports]}), 200
