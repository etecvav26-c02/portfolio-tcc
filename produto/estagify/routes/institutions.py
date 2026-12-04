"""
app/routes/institutions.py — CRUD de instituições de ensino
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt

from app import db
from app.models import Institution, SchoolResponsible
from app.auth.decorators import admin_required
from app.services.audit_service import log_action

institutions_bp = Blueprint("institutions", __name__)


@institutions_bp.get("/")
@jwt_required()
def list_institutions():
    institutions = Institution.query.filter_by(is_active=True).all()
    return jsonify({"institutions": [i.to_dict() for i in institutions]}), 200


@institutions_bp.post("/")
@jwt_required()
@admin_required
def create_institution():
    data = request.get_json(force=True) or {}
    if not data.get("name") or not data.get("cnpj"):
        return jsonify({"error": "Nome e CNPJ são obrigatórios."}), 422

    if Institution.query.filter_by(cnpj=data["cnpj"]).first():
        return jsonify({"error": "CNPJ já cadastrado."}), 409

    inst = Institution(
        name=data["name"],
        cnpj=data["cnpj"],
        address=data.get("address"),
        phone=data.get("phone"),
        email=data.get("email"),
    )
    db.session.add(inst)
    db.session.commit()
    log_action("CREATE_INSTITUTION", user_id=get_jwt_identity(),
               resource="Institution", resource_id=inst.id)
    return jsonify({"institution": inst.to_dict()}), 201


@institutions_bp.get("/<string:inst_id>")
@jwt_required()
def get_institution(inst_id):
    inst = Institution.query.get_or_404(inst_id)
    data = inst.to_dict()
    data["responsibles"] = [r.to_dict() for r in inst.responsibles]
    return jsonify({"institution": data}), 200


# ── Responsáveis escolares ──
@institutions_bp.post("/<string:inst_id>/responsibles")
@jwt_required()
def add_responsible(inst_id):
    Institution.query.get_or_404(inst_id)
    data = request.get_json(force=True) or {}
    if not data.get("name") or not data.get("identifier"):
        return jsonify({"error": "Nome e Registro obrigatórios."}), 422

    resp = SchoolResponsible(
        name=data["name"],
        identifier=data["identifier"],
        position=data.get("position"),
        email=data.get("email"),
        user_id=data.get("user_id"),
        institution_id=inst_id,
    )
    db.session.add(resp)
    db.session.commit()
    return jsonify({"responsible": resp.to_dict()}), 201


@institutions_bp.get("/<string:inst_id>/responsibles")
@jwt_required()
def list_responsibles(inst_id):
    Institution.query.get_or_404(inst_id)
    responsibles = SchoolResponsible.query.filter_by(institution_id=inst_id).all()
    return jsonify({"responsibles": [r.to_dict() for r in responsibles]}), 200
