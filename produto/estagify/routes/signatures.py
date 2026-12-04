"""
app/routes/signatures.py — Rotas de assinatura digital
"""
import os
from flask import Blueprint, request, jsonify, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity

from app import db
from app.models import Signature, Report, Internship, SignatureStatus, utcnow
from app.auth.decorators import roles_required
from app.services.signature_service import (
    generate_and_sign_report, generate_commitment_term, verify_document
)
from app.services.audit_service import log_action


signatures_bp = Blueprint("signatures", __name__)


@signatures_bp.get("/<string:sig_id>")
@jwt_required()
def get_signature(sig_id):
    """Retorna detalhes de uma assinatura."""
    sig = Signature.query.get_or_404(sig_id)
    return jsonify({"signature": sig.to_dict()}), 200


@signatures_bp.get("/internship/<string:internship_id>")
@jwt_required()
def list_by_internship(internship_id):
    """Lista todas as assinaturas de um estágio."""
    Internship.query.get_or_404(internship_id)
    sigs = Signature.query.filter_by(internship_id=internship_id).all()
    return jsonify({"signatures": [s.to_dict() for s in sigs]}), 200


@signatures_bp.post("/report/<string:report_id>/sign")
@jwt_required()
@roles_required("school", "admin")
def sign_report(report_id):
    """
    Dispara geração de PDF + assinatura digital para um relatório aprovado.
    Normalmente chamado automaticamente ao aprovar pela escola.
    """
    user_id = get_jwt_identity()
    report = Report.query.get_or_404(report_id)

    try:
        sig = generate_and_sign_report(report_id, actor_id=user_id)
        return jsonify({"signature": sig.to_dict()}), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 422
    except Exception as e:
        return jsonify({"error": f"Erro ao assinar: {str(e)}"}), 500


@signatures_bp.post("/internship/<string:internship_id>/term")
@jwt_required()
@roles_required("school", "admin")
def sign_commitment_term(internship_id):
    """Gera e assina o Termo de Compromisso de Estágio."""
    user_id = get_jwt_identity()
    try:
        sig = generate_commitment_term(internship_id, actor_id=user_id)
        return jsonify({"signature": sig.to_dict()}), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 422
    except Exception as e:
        return jsonify({"error": f"Erro ao gerar termo: {str(e)}"}), 500


@signatures_bp.get("/<string:sig_id>/download")
@jwt_required()
def download_signed_pdf(sig_id):
    """Faz download do PDF assinado."""
    sig = Signature.query.get_or_404(sig_id)

    # Tenta primeiro o PDF local
    if sig.pdf_path and os.path.exists(sig.pdf_path):
        return send_file(
            sig.pdf_path,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"documento_{sig.document_code}.pdf",
        )


    return jsonify({"error": "PDF não disponível ainda."}), 404




# ─── VALIDAÇÃO PÚBLICA ───
@signatures_bp.get("/validate/<string:document_code>")
def validate_document(document_code):
    """
    Endpoint público para validar autenticidade de um documento via código ou QR Code.
    ---
    tags: [Assinaturas & Validação]
    parameters:
      - in: path
        name: document_code
        type: string
        required: true
        description: Código alfanumérico do documento (Ex. RP-2026-XXXX ou TC-2026-XXXX)
      - in: query
        name: hash
        type: string
        required: false
        description: Hash SHA-256 opcional para validação rigorosa de integridade
    responses:
      200:
        description: Documento autêntico e íntegro
      404:
        description: Documento não localizado ou inválido
    """
    hash_param = request.args.get("hash")
    result = verify_document(document_code, hash_param)
    return jsonify(result), 200 if result["valid"] else 404
