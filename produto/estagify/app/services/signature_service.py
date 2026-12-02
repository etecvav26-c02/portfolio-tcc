"""
app/services/signature_service.py
Orquestra: geração do PDF (com template da escola) → hash SHA-256 →
           assinatura digital criptográfica local (pyHanko / PAdES).
"""
import os
import hashlib
from datetime import date, datetime, timezone

from flask import current_app

from app import db
from app.models import (
    Signature, Report, Internship, User, Company, Institution,
    SchoolResponsible, DailyEntry, ReportType, ReportStatus, SignatureStatus, utcnow
)
from app.pdf.generator import PDFGenerator

from app.services.audit_service import log_action
from app.services.notification_service import notify_document_signed


def _fmt(d):
    """Formata date/datetime para string dd/mm/aaaa."""
    if d is None:
        return ""
    if hasattr(d, "strftime"):
        return d.strftime("%d/%m/%Y")
    return str(d)


def resolve_pdf_path(pdf_path: str) -> str:
    """
    Resolve dinamicamente o caminho do PDF no disco, mesmo que tenha sido
    movido para subdiretórios (ex: Teste6, Testes5) ou gerado em outro caminho base.
    """
    if not pdf_path:
        return ""
    if os.path.exists(pdf_path):
        return pdf_path

    fname = os.path.basename(pdf_path)
    if not fname:
        return ""

    try:
        base = current_app.config.get("PDF_FOLDER", "instance/pdfs")
    except Exception:
        base = "instance/pdfs"

    direct = os.path.join(base, fname)
    if os.path.exists(direct):
        return direct

    if os.path.exists(base):
        for root, _, files in os.walk(base):
            if fname in files:
                return os.path.join(root, fname)

    return pdf_path


def _build_report_data(report: Report, doc_hash: str = "") -> dict:
    """Monta o dict completo para o PDFGenerator a partir de um Report."""
    internship: Internship = report.internship
    student:    User       = report.student
    company:    Company    = internship.company
    institution: Institution = internship.institution

    school_resp = (
        SchoolResponsible.query
        .filter_by(institution_id=institution.id)
        .first()
    )

    # Total de horas do período (soma do registro diário)
    total_period_hours = sum(
        float(e.hours_worked or 0) for e in report.daily_entries
    ) or internship.total_hours or ""

    is_draft = (report.status == ReportStatus.DRAFT)
    is_preview = (doc_hash == "PREVIEW")

    student_signed = bool(not is_draft and (report.sent_at or report.status in (
        ReportStatus.SENT, ReportStatus.COMPANY_APPROVED, ReportStatus.SCHOOL_APPROVED, ReportStatus.SIGNED
    )))
    company_signed = bool(not is_draft and (report.company_approved_at or report.status in (
        ReportStatus.COMPANY_APPROVED, ReportStatus.SCHOOL_APPROVED, ReportStatus.SIGNED
    )))
    school_signed = bool(not is_draft and (report.school_approved_at or report.status in (
        ReportStatus.SCHOOL_APPROVED, ReportStatus.SIGNED
    )))

    return {
        # identificação
        "report_id":          report.id,
        "internship_id":      internship.id,
        "document_hash":      doc_hash,
        "is_preview":         is_preview,
        "student_signed":     student_signed,
        "company_signed":     company_signed,
        "school_signed":      school_signed,
        "student_sign_date":  _fmt(report.sent_at or report.created_at) if student_signed else "",
        "company_sign_date":  _fmt(report.company_approved_at) if company_signed else "",
        "school_sign_date":   _fmt(report.school_approved_at) if school_signed else "",
        # aluno
        "student_name":       student.name,
        "student_cpf":        student.identifier,
        "course":             "Técnico em Informática para Internet",
        "turno":              "",
        "last_enrollment_year": "",
        # empresa
        "company_name":       company.corporate_name,
        "company_cnpj":       company.cnpj,
        "company_address":    f"{company.address or ''} — {company.city or ''}/{company.state or ''}",
        "company_phone":      company.phone or "",
        "company_email":      company.email or "",
        "company_city":       company.city or "",
        "company_activity":   "",
        # supervisor
        "supervisor_name":    internship.supervisor_name or "",
        "supervisor_cpf":     internship.supervisor_cpf or "",
        "supervisor_role":    internship.supervisor_role or "",
        "supervisor_email":   "",
        "supervisor_rg":      "",
        "supervisor_council": "",
        # instituição
        "institution_name":   institution.name,
        "institution_cnpj":   institution.cnpj,
        # estágio
        "sector":             internship.sector or "",
        "start_date":         _fmt(internship.start_date),
        "end_date":           _fmt(internship.end_date),
        "weekly_hours":       internship.weekly_hours,
        "total_hours":        internship.total_hours,
        # relatório
        "period_start":       _fmt(report.period_start),
        "period_end":         _fmt(report.period_end),
        "total_period_hours": f"{total_period_hours:.0f}" if total_period_hours else "",
        "objectives":         report.objectives or "",
        "planned_activities": report.planned_activities or "",
        "activities_text":    report.objectives or "",        # seção IV inicial
        "activities_summary": report.activities_summary or "",
        "evaluation":         report.evaluation or "",
        "final_considerations": report.final_considerations or "",
        "observations":       report.observations or "",
        # responsável escolar
        "school_responsible":     school_resp.name if school_resp else "",
        "school_responsible_cpf": school_resp.identifier  if school_resp else "",
        # datas de aprovação
        "signed_date":        _fmt(report.school_approved_at or report.company_approved_at or report.sent_at) if (school_signed or company_signed or student_signed) else "",
        # registros diários
        "daily_entries":      [e.to_dict() for e in report.daily_entries],
    }


def _build_internship_data(internship: Internship, doc_hash: str = "") -> dict:
    """Monta o dict para o Termo de Compromisso."""
    student    = internship.student
    company    = internship.company
    institution = internship.institution
    school_resp = SchoolResponsible.query.filter_by(
        institution_id=institution.id).first()

    is_preview = (doc_hash == "PREVIEW")

    return {
        "internship_id":      internship.id,
        "document_hash":      doc_hash,
        "is_preview":         is_preview,
        "student_signed":     not is_preview,
        "company_signed":     not is_preview,
        "school_signed":      not is_preview,
        "student_sign_date":  _fmt(datetime.now(timezone.utc)) if not is_preview else "",
        "company_sign_date":  _fmt(datetime.now(timezone.utc)) if not is_preview else "",
        "school_sign_date":   _fmt(datetime.now(timezone.utc)) if not is_preview else "",
        "student_name":       student.name,
        "student_cpf":        student.identifier,
        "course":             "Técnico em Informática para Internet",
        "company_name":       company.corporate_name,
        "company_cnpj":       company.cnpj,
        "company_address":    f"{company.address or ''} — {company.city or ''}/{company.state or ''}",
        "company_phone":      company.phone or "",
        "company_email":      company.email or "",
        "institution_name":   institution.name,
        "institution_cnpj":   institution.cnpj,
        "start_date":         _fmt(internship.start_date),
        "end_date":           _fmt(internship.end_date),
        "weekly_hours":       internship.weekly_hours,
        "total_hours":        internship.total_hours,
        "sector":             internship.sector or "",
        "supervisor_name":    internship.supervisor_name or "",
        "supervisor_cpf":     internship.supervisor_cpf or "",
        "supervisor_role":    internship.supervisor_role or "",
        "school_responsible":     school_resp.name if school_resp else "",
        "school_responsible_cpf": school_resp.identifier  if school_resp else "",
        "signed_date":        _fmt(datetime.now(timezone.utc)) if not is_preview else "",
    }


def _signers_from_report(report: Report) -> list:
    internship = report.internship
    student    = report.student
    company    = internship.company
    institution = internship.institution
    school_resp = SchoolResponsible.query.filter_by(
        institution_id=institution.id).first()

    signers = [
        {"name": student.name,  "email": student.email,
         "cpf": student.identifier,    "role": "student"},
        {"name": internship.supervisor_name or company.corporate_name,
         "email": company.email or "",
         "cpf": internship.supervisor_cpf or "",
         "role": "company"},
    ]
    if school_resp:
        signers.append({
            "name":  school_resp.name,
            "email": school_resp.email or "",
            "cpf":   school_resp.identifier,
            "role":  "school",
        })
    return signers


def _signers_from_internship(internship: Internship) -> list:
    student    = internship.student
    company    = internship.company
    institution = internship.institution
    school_resp = SchoolResponsible.query.filter_by(
        institution_id=institution.id).first()

    signers = [
        {"name": student.name,  "email": student.email,
         "cpf": student.identifier,    "role": "student"},
        {"name": internship.supervisor_name or company.corporate_name,
         "email": company.email or "",
         "cpf":   internship.supervisor_cpf or "",
         "role":  "company"},
    ]
    if school_resp:
        signers.append({
            "name":  school_resp.name,
            "email": school_resp.email or "",
            "cpf":   school_resp.identifier,
            "role":  "school",
        })
    return signers


def _get_party_locations(doc_type: str, role: str) -> list:
    """
    Retorna as coordenadas (página e box) de todas as seções do documento onde o papel (student, company, school) assina.
    """
    if doc_type == "commitment_term":
        if role == "student":
            return [{"page": 0, "box": (57, 110, 215, 160)}]
        elif role == "company":
            return [{"page": 0, "box": (217, 110, 375, 160)}]
        elif role == "school":
            return [{"page": 0, "box": (377, 110, 535, 160)}]

    elif doc_type == ReportType.INITIAL:
        if role == "student":
            return [
                {"page": 1, "box": (57, 110, 295, 160)},
                {"page": 2, "box": (57, 240, 295, 290)},
                {"page": 3, "box": (57, 110, 295, 160)},
                {"page": 4, "box": (57, 110, 295, 160)},
            ]
        elif role == "company":
            return [
                {"page": 1, "box": (297, 110, 535, 160)},
                {"page": 2, "box": (297, 240, 535, 290)},
                {"page": 4, "box": (297, 110, 535, 160)},
            ]

    elif doc_type == ReportType.PARTIAL:
        if role == "student":
            return [
                {"page": 1, "box": (57, 110, 295, 160)},
                {"page": 2, "box": (57, 110, 295, 160)},
            ]
        elif role == "company":
            return [
                {"page": 2, "box": (297, 110, 535, 160)},
            ]

    elif doc_type == ReportType.FINAL:
        if role == "student":
            return [{"page": 1, "box": (57, 110, 215, 160)}]
        elif role == "company":
            return [{"page": 1, "box": (217, 110, 375, 160)}]
        elif role == "school":
            return [{"page": 1, "box": (377, 110, 535, 160)}]

    elif doc_type == ReportType.SINGLE:
        if role == "student":
            return [
                {"page": 1, "box": (57, 110, 295, 160)},
                {"page": 2, "box": (57, 240, 295, 290)},
                {"page": 3, "box": (57, 110, 215, 160)},
                {"page": 4, "box": (57, 110, 295, 160)},
            ]
        elif role == "company":
            return [
                {"page": 1, "box": (297, 110, 535, 160)},
                {"page": 2, "box": (297, 240, 535, 290)},
                {"page": 3, "box": (217, 110, 375, 160)},
                {"page": 4, "box": (297, 110, 535, 160)},
            ]
        elif role == "school":
            return [
                {"page": 3, "box": (377, 110, 535, 160)},
            ]

    return [{"page": 0, "box": (50, 50, 250, 120)}]


def _sign_all_parties_pyhanko(input_pdf_path: str, output_pdf_path: str, signers: list, doc_type: str, cert_folder: str, passphrase: str) -> str:
    """
    Assina o PDF sequencialmente (PAdES incremental) para todos os signatários informados nas seções correspondentes de cada página.
    """
    from app.services.pyhanko_service import sign_pdf_with_pyhanko, get_or_create_signer_cert

    pdf_folder = os.path.dirname(output_pdf_path)
    current_input = input_pdf_path
    temp_files = []

    try:
        for idx, s in enumerate(signers):
            signer_cert = get_or_create_signer_cert(
                cert_folder=cert_folder,
                name=s["name"],
                role=s["role"],
                cpf=s.get("cpf", ""),
                passphrase=passphrase
            )

            locations = _get_party_locations(doc_type, s["role"])

            is_last = (idx == len(signers) - 1)
            step_output = output_pdf_path if is_last else os.path.join(pdf_folder, f"tmp_{idx}_{os.path.basename(output_pdf_path)}")
            if not is_last:
                temp_files.append(step_output)

            sign_pdf_with_pyhanko(
                input_pdf_path=current_input,
                output_pdf_path=step_output,
                signer_name=s["name"],
                signer_role=s["role"],
                p12_path=signer_cert,
                passphrase=passphrase,
                signer_cpf=s.get("cpf", ""),
                locations=locations
            )
            current_input = step_output
    finally:
        for tf in temp_files:
            if os.path.exists(tf):
                try:
                    os.remove(tf)
                except Exception:
                    pass

    return output_pdf_path


# ══════════════════════════════════════════════════════════════════════════════
# FLUXO PRINCIPAL: RELATÓRIO
# ══════════════════════════════════════════════════════════════════════════════
def generate_and_sign_report(report_id: str, actor_id: str = None) -> Signature:
    """
    1. Gera PDF com template da escola (sem hash ainda).
    2. Calcula SHA-256 do PDF → insere no dict.
    3. Regenera PDF com hash visível no QR/rodapé.
    4. Assina digitalmente em sequência para TODOS os signatários via pyHanko em todas as seções.
    5. Persiste Signature e notifica.
    """
    report = Report.query.get(report_id)
    if not report:
        raise ValueError("Relatório não encontrado.")

    pdf_folder = current_app.config.get("PDF_FOLDER", "pdfs")
    gen        = PDFGenerator(pdf_folder=pdf_folder)


    # ── Passo 1: gera PDF sem hash (primeiro passe) ─────────────────────
    data = _build_report_data(report, doc_hash="")
    path, pdf_bytes = _generate_by_type(gen, report, data)

    # ── Passo 2: calcula hash real ───────────────────────────────────────
    doc_hash = hashlib.sha256(pdf_bytes).hexdigest()

    # ── Passo 3: regenera com hash embutido ─────────────────────────────
    data["document_hash"] = doc_hash
    path, pdf_bytes = _generate_by_type(gen, report, data)

    # Atualiza o relatório
    report.pdf_path        = path
    report.pdf_generated_at = utcnow()

    # ── Passo 4: assina digitalmente em sequência para TODOS os signatários nas seções correspondentes ──
    cert_folder = current_app.config.get("CERT_FOLDER", "certs")
    passphrase = current_app.config.get("PYHANKO_PASSPHRASE", "estagify-secure-pass")

    signed_pdf_path = os.path.join(pdf_folder, f"signed_{os.path.basename(path)}")
    signers = _signers_from_report(report)
    _sign_all_parties_pyhanko(
        input_pdf_path=path,
        output_pdf_path=signed_pdf_path,
        signers=signers,
        doc_type=report.report_type,
        cert_folder=cert_folder,
        passphrase=passphrase
    )

    # Calcula hash real e definitivo do documento assinado gerado pelo pyHanko
    final_signed_hash = doc_hash
    if os.path.exists(signed_pdf_path):
        with open(signed_pdf_path, "rb") as f:
            final_signed_hash = hashlib.sha256(f.read()).hexdigest()

    # O PDF oficial do relatório passa a ser o assinado
    report.pdf_path        = signed_pdf_path
    report.pdf_generated_at = utcnow()

    # ── Passo 5: persiste Signature ──────────────────────────────────────
    sig = Signature.query.filter_by(report_id=report_id).first()
    if not sig:
        sig = Signature(internship_id=report.internship_id, report_id=report.id)  # type: ignore
        db.session.add(sig)

    prefix = "RU" if report.report_type == ReportType.SINGLE else f"R{report.report_type[0].upper()}"
    doc_code = f"{prefix}-{report.id[:8].upper()}"
    sig.document_code        = doc_code
    sig.document_hash        = final_signed_hash
    sig.hmac_signature       = final_signed_hash[:32]
    sig.pdf_path             = signed_pdf_path
    sig.validation_url       = f"https://estagify.com.br/validar/{doc_code}"
    sig.status                = SignatureStatus.SIGNED
    sig.signed_by_student_at  = utcnow()
    sig.signed_by_company_at  = utcnow()
    sig.signed_by_school_at   = utcnow()

    db.session.commit()

    log_action("SIGN_DOCUMENT", user_id=actor_id,
               resource="Signature", resource_id=sig.id,
               details=f"Relatório {report.report_type} | Doc: {doc_code} | Provider: pyhanko")
    notify_document_signed(report.internship_id, report.student_id)
    return sig


def _generate_by_type(gen: PDFGenerator, report: Report, data: dict):
    if report.report_type == ReportType.INITIAL:
        return gen.generate_initial_report(data)
    elif report.report_type == ReportType.PARTIAL:
        return gen.generate_partial_report(data)
    elif report.report_type == ReportType.FINAL:
        return gen.generate_final_report(data)
    elif report.report_type == ReportType.SINGLE:
        return gen.generate_single_report(data)
    else:
        raise ValueError(f"Tipo desconhecido: {report.report_type}")


def generate_report_preview_pdf(report_id: str) -> str:
    """Gera o PDF do relatório para visualização/revisão refletindo o estágio atual das assinaturas."""
    report = Report.query.get(report_id)
    if not report:
        raise ValueError("Relatório não encontrado.")

    pdf_folder = current_app.config.get("PDF_FOLDER", "pdfs")
    gen = PDFGenerator(pdf_folder=pdf_folder)
    data = _build_report_data(report, doc_hash="PREVIEW")
    path, _ = _generate_by_type(gen, report, data)
    return path


def generate_report_preview_from_raw(data_dict: dict, report_type: str) -> str:
    """Gera PDF de prévia a partir de um dicionário montado em tempo de execução."""
    pdf_folder = current_app.config.get("PDF_FOLDER", "pdfs")
    gen = PDFGenerator(pdf_folder=pdf_folder)
    data_dict["document_hash"] = "PREVIEW"
    data_dict["is_preview"] = True
    data_dict["student_signed"] = False
    data_dict["company_signed"] = False
    data_dict["school_signed"] = False
    data_dict["student_sign_date"] = ""
    data_dict["company_sign_date"] = ""
    data_dict["school_sign_date"] = ""
    data_dict["signed_date"] = ""
    dummy_report = type("DummyReport", (), {"report_type": report_type})()
    path, _ = _generate_by_type(gen, dummy_report, data_dict)
    return path


# ══════════════════════════════════════════════════════════════════════════════
# TERMO DE COMPROMISSO
# ══════════════════════════════════════════════════════════════════════════════
def generate_commitment_term(internship_id: str, actor_id: str = None) -> Signature:
    internship = Internship.query.get(internship_id)
    if not internship:
        raise ValueError("Estágio não encontrado.")

    pdf_folder = current_app.config.get("PDF_FOLDER", "pdfs")
    gen        = PDFGenerator(pdf_folder=pdf_folder)


    # Passo 1: gera sem hash
    data = _build_internship_data(internship, "")
    path, pdf_bytes = gen.generate_commitment_term(data)

    # Passo 2: hash real
    doc_hash = hashlib.sha256(pdf_bytes).hexdigest()

    # Passo 3: regenera com hash
    data["document_hash"] = doc_hash
    path, pdf_bytes = gen.generate_commitment_term(data)

    # Passo 4: assina digitalmente em sequência para TODOS os signatários nas seções correspondentes
    cert_folder = current_app.config.get("CERT_FOLDER", "certs")
    passphrase = current_app.config.get("PYHANKO_PASSPHRASE", "estagify-secure-pass")

    signed_pdf_path = os.path.join(pdf_folder, f"signed_{os.path.basename(path)}")
    signers = _signers_from_internship(internship)
    _sign_all_parties_pyhanko(
        input_pdf_path=path,
        output_pdf_path=signed_pdf_path,
        signers=signers,
        doc_type="commitment_term",
        cert_folder=cert_folder,
        passphrase=passphrase
    )

    # Passo 5: persiste
    final_signed_hash = doc_hash
    if os.path.exists(signed_pdf_path):
        with open(signed_pdf_path, "rb") as f:
            final_signed_hash = hashlib.sha256(f.read()).hexdigest()

    doc_code = f"TC-{internship.id[:8].upper()}"
    sig = Signature( 
        internship_id   = internship.id, # type: ignore
        document_code   = doc_code, # type: ignore
        document_hash   = final_signed_hash, # type: ignore
        hmac_signature  = final_signed_hash[:32], # type: ignore
        pdf_path        = signed_pdf_path, # type: ignore
        validation_url  = f"https://estagify.com.br/validar/{doc_code}", # type: ignore
        status          = SignatureStatus.SIGNED, # type: ignore
        signed_by_student_at = utcnow(), # type: ignore
        signed_by_company_at = utcnow(), # type: ignore
        signed_by_school_at  = utcnow(), # type: ignore
    ) 

    db.session.add(sig)
    db.session.commit()

    log_action("SIGN_COMMITMENT_TERM", user_id=actor_id,
               resource="Signature", resource_id=sig.id,
               details=f"Termo | Estágio: {internship.id} | Provider: pyhanko")
    return sig


# ══════════════════════════════════════════════════════════════════════════════
# VALIDAÇÃO PÚBLICA
# ══════════════════════════════════════════════════════════════════════════════
def verify_document(document_code: str, document_hash: str = None) -> dict:
    code = (document_code or "").strip().upper()
    sig = Signature.query.filter_by(document_code=code).first()
    if not sig:
        return {"valid": False, "message": "Documento não encontrado no sistema.", "document_code": code}

    internship = sig.internship
    report = sig.report
    student = internship.student if internship else (report.student if report else None)
    company = internship.company if internship else None
    institution = internship.institution if internship else None

    def _mask_cpf(val):
        if not val:
            return ""
        digits = "".join(filter(str.isdigit, str(val)))
        if len(digits) == 11:
            return f"{digits[:3]}.***.***-{digits[-2:]}"
        elif len(digits) == 14:
            return f"{digits[:2]}.***.***/{digits[8:12]}-{digits[-2:]}"
        return val[:3] + "***" if len(val) > 3 else "***"

    doc_title = "Termo de Compromisso de Estágio"
    if report:
        types_map = {
            "initial": "Relatório Inicial de Estágio",
            "partial": "Relatório Parcial / Mensal de Estágio",
            "final": "Relatório Final de Estágio",
            "single": "Relatório de Estágio Único",
        }
        doc_title = types_map.get(report.report_type, f"Relatório de Estágio ({report.report_type})")

    real_pdf_path = resolve_pdf_path(sig.pdf_path)

    result = {
        "valid": True,
        "document_code": code,
        "document_type": doc_title,
        "status": sig.status,
        "document_hash": sig.document_hash,
        "student_name": student.name if student else "Aluno(a)",
        "student_cpf": _mask_cpf(student.identifier) if student else "",
        "company_name": company.corporate_name if company else (internship.supervisor_name if internship else "Empresa Concedente"),
        "institution_name": institution.name if institution else "Escola Técnica Estadual Vasco Antônio Venchiarutti",
        "signed_by_student_at": sig.signed_by_student_at.strftime("%d/%m/%Y às %H:%M") if sig.signed_by_student_at else None,
        "signed_by_company_at": sig.signed_by_company_at.strftime("%d/%m/%Y às %H:%M") if sig.signed_by_company_at else None,
        "signed_by_school_at": sig.signed_by_school_at.strftime("%d/%m/%Y às %H:%M") if sig.signed_by_school_at else None,
        "signed_at": sig.signed_by_school_at.isoformat() if sig.signed_by_school_at else None,
        "created_at": sig.created_at.strftime("%d/%m/%Y às %H:%M") if sig.created_at else None,
        "has_pdf": bool(real_pdf_path and os.path.exists(real_pdf_path)),
    }

    file_matches = True
    if document_hash:
        target_hash = document_hash.lower().strip()
        matched = False
        if sig.document_hash and sig.document_hash.lower().strip() == target_hash:
            matched = True
        elif real_pdf_path and os.path.exists(real_pdf_path):
            try:
                with open(real_pdf_path, "rb") as f:
                    disk_hash = hashlib.sha256(f.read()).hexdigest().lower()
                if disk_hash == target_hash:
                    matched = True
            except Exception:
                pass
        
        # Também verifica versão pré-pyhanko se existir no mesmo diretório
        if not matched and real_pdf_path:
            dir_name = os.path.dirname(real_pdf_path)
            base_name = os.path.basename(real_pdf_path).replace("signed_", "")
            unsigned_path = os.path.join(dir_name, base_name)
            if os.path.exists(unsigned_path):
                try:
                    with open(unsigned_path, "rb") as f:
                        if hashlib.sha256(f.read()).hexdigest().lower() == target_hash:
                            matched = True
                except Exception:
                    pass

        if not matched:
            result["valid"] = False
            result["message"] = "Alerta de Integridade: O arquivo PDF enviado não confere com o documento oficial registrado (possível adulteração)."
            file_matches = False

    if not file_matches:
        pass
    elif sig.status != SignatureStatus.SIGNED:
        result["message"] = "Documento em trâmite de assinatura — aguardando homologação final."
    else:
        result["message"] = "Documento autêntico, íntegro e homologado pela ETEC VAV."

    return result
