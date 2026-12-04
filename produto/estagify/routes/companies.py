"""
app/routes/companies.py — CRUD de empresas
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt

from app import db
from app.models import Company
from app.auth.decorators import admin_required
from app.services.audit_service import log_action

companies_bp = Blueprint("companies", __name__)


@companies_bp.get("/")
@jwt_required()
def list_companies():
    page = int(request.args.get("page", 1))
    per_page = min(int(request.args.get("per_page", 20)), 100)
    pagination = Company.query.filter_by(is_active=True).order_by(
        Company.corporate_name).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({
        "companies": [c.to_dict() for c in pagination.items],
        "total": pagination.total,
        "page": page,
    }), 200


@companies_bp.post("/")
@jwt_required()
def create_company():
    data = request.get_json(force=True) or {}
    required = ["corporate_name", "cnpj"]
    for f in required:
        if not data.get(f):
            return jsonify({"error": f"Campo obrigatório: {f}"}), 422

    if Company.query.filter_by(cnpj=data["cnpj"]).first():
        return jsonify({"error": "CNPJ já cadastrado."}), 409

    company = Company(
        corporate_name=data["corporate_name"],
        trade_name=data.get("trade_name"),
        cnpj=data["cnpj"],
        address=data.get("address"),
        city=data.get("city"),
        state=data.get("state"),
        zip_code=data.get("zip_code"),
        phone=data.get("phone"),
        email=data.get("email"),
        responsible_user_id=get_jwt_identity(),
    )
    db.session.add(company)
    db.session.commit()
    log_action("CREATE_COMPANY", user_id=get_jwt_identity(),
               resource="Company", resource_id=company.id)
    return jsonify({"message": "Empresa criada.", "company": company.to_dict()}), 201


@companies_bp.get("/<string:company_id>")
@jwt_required()
def get_company(company_id):
    company = Company.query.get_or_404(company_id)
    return jsonify({"company": company.to_dict()}), 200


@companies_bp.patch("/<string:company_id>")
@jwt_required()
def update_company(company_id):
    company = Company.query.get_or_404(company_id)
    claims = get_jwt()
    if (claims.get("role") != "admin" and
            str(company.responsible_user_id) != get_jwt_identity()):
        return jsonify({"error": "Acesso negado."}), 403

    data = request.get_json(force=True) or {}
    for f in ["corporate_name", "trade_name", "address", "city",
              "state", "zip_code", "phone", "email"]:
        if f in data:
            setattr(company, f, data[f])
    db.session.commit()
    log_action("UPDATE_COMPANY", user_id=get_jwt_identity(),
               resource="Company", resource_id=company_id)
    return jsonify({"company": company.to_dict()}), 200
