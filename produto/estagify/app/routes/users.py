"""
app/routes/users.py — CRUD de usuários
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from marshmallow import Schema, fields, validate, ValidationError

from app import db
from app.models import User
from app.auth.decorators import admin_required
from app.services.audit_service import log_action

users_bp = Blueprint("users", __name__)


@users_bp.get("/")
@jwt_required()
@admin_required
def list_users():
    """Lista todos os usuários (admin only)."""
    role = request.args.get("role")
    page = int(request.args.get("page", 1))
    per_page = min(int(request.args.get("per_page", 20)), 100)

    query = User.query
    if role:
        query = query.filter_by(role=role)
    pagination = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False)

    return jsonify({
        "users": [u.to_dict() for u in pagination.items],
        "total": pagination.total,
        "page": page,
        "pages": pagination.pages,
    }), 200


@users_bp.get("/<string:user_id>")
@jwt_required()
def get_user(user_id):
    """Retorna um usuário. Admin vê qualquer um; usuário vê a si mesmo."""
    claims = get_jwt()
    current_id = get_jwt_identity()
    if claims.get("role") != "admin" and current_id != user_id:
        return jsonify({"error": "Acesso negado."}), 403
    user = User.query.get_or_404(user_id, description="Usuário não encontrado.")
    return jsonify({"user": user.to_dict()}), 200


@users_bp.patch("/<string:user_id>")
@jwt_required()
def update_user(user_id):
    """Atualiza perfil do usuário."""
    claims = get_jwt()
    current_id = get_jwt_identity()
    if claims.get("role") != "admin" and current_id != user_id:
        return jsonify({"error": "Acesso negado."}), 403

    user = User.query.get_or_404(user_id)
    data = request.get_json(force=True) or {}

    allowed = ["name", "phone", "photo_url"]
    if claims.get("role") == "admin":
        allowed += ["is_active", "role"]

    for field in allowed:
        if field in data:
            setattr(user, field, data[field])

    if "password" in data and len(data["password"]) >= 6:
        user.set_password(data["password"])

    db.session.commit()
    log_action("UPDATE_USER", user_id=current_id, resource="User", resource_id=user_id)
    return jsonify({"message": "Usuário atualizado.", "user": user.to_dict()}), 200


@users_bp.delete("/<string:user_id>")
@jwt_required()
@admin_required
def delete_user(user_id):
    """Desativa (soft delete) um usuário."""
    user = User.query.get_or_404(user_id)
    user.is_active = False
    db.session.commit()
    log_action("DEACTIVATE_USER", user_id=get_jwt_identity(),
               resource="User", resource_id=user_id)
    return jsonify({"message": "Usuário desativado."}), 200
