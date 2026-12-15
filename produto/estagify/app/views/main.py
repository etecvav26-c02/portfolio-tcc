import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file, abort, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from app import login_manager
from app.models import User

main_bp = Blueprint("main", __name__)


@login_manager.user_loader
def load_user(user_id):
    try:
        return User.query.get(user_id)
    except Exception:
        return None


@main_bp.route("/")
def index():
    return render_template("index.html")


@main_bp.route("/login", methods=["GET"])
def login_page():
    return render_template("index.html")


@main_bp.route("/login", methods=["POST"])
def login_post():
    email = request.form.get("email")
    password = request.form.get("password")
    if not email or not password:
        flash("Email e senha são necessários", "danger")
        return redirect(url_for("main.login_page"))

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        flash("Credenciais inválidas", "danger")
        return redirect(url_for("main.login_page"))

    login_user(user)
    return redirect(url_for("main.dashboard"))


@main_bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("main.index"))


@main_bp.route("/api/session/logout", methods=["POST"])
def session_logout():
    """Destrói a sessão Flask-Login (chamado pelo JS ao fazer logout da SPA)."""
    logout_user()
    return jsonify({"ok": True}), 200


# ─── DOWNLOAD DE PDF VIA SESSÃO (para Flask-Admin) ───
@main_bp.route("/admin/download-pdf/<string:report_id>")
@login_required
def admin_download_pdf(report_id):
    """Rota de download de PDF para o painel admin usando sessão Flask-Login."""
    if current_user.role not in ("admin", "school"):
        abort(403)

    import os
    from app.models import Report, ReportStatus
    from app.services.signature_service import resolve_pdf_path

    report = Report.query.get_or_404(report_id)
    pdf_file = None

    # Prioriza PDF assinado
    if report.signature and report.signature.pdf_path:
        p = resolve_pdf_path(report.signature.pdf_path)
        if p and os.path.exists(p):
            pdf_file = p
    if not pdf_file and report.pdf_path:
        p = resolve_pdf_path(report.pdf_path)
        if p and os.path.exists(p):
            pdf_file = p

    if not pdf_file or not os.path.exists(pdf_file):
        abort(404)

    return send_file(
        pdf_file,
        mimetype="application/pdf",
        as_attachment=False,
        download_name=f"relatorio_{report.report_type}_{report.id[:8]}.pdf",
    )


@main_bp.route("/dashboard")
def dashboard():
    if not current_user.is_authenticated:
        return redirect(url_for("main.login_page"))
    role = getattr(current_user, "role", None)
    if role == "student":
        return redirect(url_for("main.student"))
    if role == "company":
        return redirect(url_for("main.company"))
    if role == "school":
        return redirect(url_for("main.school"))
    return render_template("index.html")


@main_bp.route("/student")
@login_required
def student():
    return render_template("index.html")


@main_bp.route("/company")
@login_required
def company():
    return render_template("index.html")


@main_bp.route("/school")
@login_required
def school():
    return render_template("index.html")


# ─── PÁGINA PÚBLICA DE VALIDAÇÃO DE DOCUMENTOS (QR CODE & UPLOAD) ───
@main_bp.route("/validar", methods=["GET", "POST"])
@main_bp.route("/validar/<string:document_code>", methods=["GET", "POST"])
def validate_page(document_code=None):
    import hashlib
    from app.services.signature_service import verify_document
    from app.models import Signature

    code = document_code or request.args.get("codigo") or request.args.get("code") or request.form.get("codigo")
    result = None
    uploaded_hash = None
    file_validation = False

    if request.method == "POST" and "pdf_file" in request.files:
        file = request.files["pdf_file"]
        if file and file.filename and file.filename.lower().endswith(".pdf"):
            file_validation = True
            content = file.read()

            # Validação de Segurança: Magic Bytes para garantir que é um PDF binário legítimo
            if not content.startswith(b"%PDF-"):
                result = {
                    "valid": False,
                    "message": "Arquivo inválido ou corrompido: o arquivo enviado não possui assinatura binária de PDF válida (%PDF-).",
                    "document_code": "N/D",
                    "uploaded_hash": hashlib.sha256(content).hexdigest(),
                    "file_validated": True
                }
                return render_template("validate.html", code=code, result=result, uploaded_hash=result["uploaded_hash"])

            uploaded_hash = hashlib.sha256(content).hexdigest()
            # Se não informou código manualmente, tenta localizar a assinatura
            if not code:
                import io, re
                # 1) Tenta extrair o código do documento diretamente do texto/streams do PDF via pyHanko
                try:
                    from pyhanko.pdf_utils.reader import PdfFileReader
                    reader = PdfFileReader(io.BytesIO(content))
                    for page in reader.root['/Pages']['/Kids']:
                        p_obj = page.get_object()
                        cnts = p_obj.get('/Contents')
                        if cnts:
                            if not isinstance(cnts, list):
                                cnts = [cnts]
                            for c in cnts:
                                stream_data = c.get_object().data.decode('latin1', 'ignore')
                                matches = re.findall(r'(?:RI|RP|RF|RU|TC)-[A-F0-9]{8}', stream_data)
                                if matches:
                                    code = matches[0]
                                    break
                        if code:
                            break
                except Exception:
                    pass

                # 2) Tenta extrair código pelo nome do arquivo enviado
                if not code and file.filename:
                    # ex: relatorio_parcial_RP-BAAFC120.pdf
                    m = re.search(r'(?:RI|RP|RF|RU|TC)-[A-F0-9]{8}', file.filename, re.IGNORECASE)
                    if m:
                        code = m.group(0).upper()
                    else:
                        # ex: relatorio_estagify_baafc120.pdf
                        m_hex = re.search(r'([a-f0-9]{8})\.pdf', file.filename, re.IGNORECASE)
                        if m_hex:
                            hex_part = m_hex.group(1).upper()
                            candidate_sig = Signature.query.filter(Signature.document_code.like(f"%{hex_part}%")).first()
                            if candidate_sig:
                                code = candidate_sig.document_code

                # 3) Busca direta por hash no banco
                if not code:
                    sig = Signature.query.filter_by(document_hash=uploaded_hash).first()
                    if sig:
                        code = sig.document_code

                # 4) Busca comparando o hash de arquivos em disco
                if not code:
                    from app.services.signature_service import resolve_pdf_path
                    for candidate in Signature.query.all():
                        real_p = resolve_pdf_path(candidate.pdf_path)
                        if real_p and os.path.exists(real_p):
                            try:
                                with open(real_p, "rb") as f:
                                    if hashlib.sha256(f.read()).hexdigest() == uploaded_hash:
                                        code = candidate.document_code
                                        break
                            except Exception:
                                continue

    if code:
        code = code.strip().upper()
        result = verify_document(code, document_hash=uploaded_hash)
        if file_validation and uploaded_hash:
            result["uploaded_hash"] = uploaded_hash
            result["file_validated"] = True
    elif file_validation:
        result = {
            "valid": False,
            "message": "Nenhum documento oficial correspondente a este arquivo PDF foi encontrado no sistema Estagify.",
            "document_code": "N/D",
            "uploaded_hash": uploaded_hash,
            "file_validated": True
        }

    return render_template("validate.html", code=code, result=result, uploaded_hash=uploaded_hash)


@main_bp.route("/validar/<string:document_code>/pdf")
def validate_pdf_download(document_code):
    import os
    from flask import send_file, abort
    from app.models import Signature
    from app.services.signature_service import resolve_pdf_path
    sig = Signature.query.filter_by(document_code=document_code.strip().upper()).first()
    if not sig:
        abort(404)
    real_path = resolve_pdf_path(sig.pdf_path)
    if not real_path or not os.path.exists(real_path):
        abort(404)
    return send_file(
        real_path,
        mimetype="application/pdf",
        as_attachment=False,
        download_name=f"documento_autenticado_{sig.document_code}.pdf"
    )
