"""
app/routes/auth.py — Rotas de autenticação
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from marshmallow import Schema, fields, validate, ValidationError

from app import db
from app.models import User
from app.services.auth_service import login, refresh_access
from app.services.audit_service import log_action

auth_bp = Blueprint("auth", __name__)


class LoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.Str(required=True, validate=validate.Length(min=6))


class RegisterSchema(Schema):
    name = fields.Str(required=True, validate=validate.Length(min=2, max=200))
    identifier = fields.Str(required=True, validate=validate.Length(min=6, max=14))
    email = fields.Email(required=True)
    phone = fields.Str(load_default=None)
    password = fields.Str(required=True, validate=validate.Length(min=6))
    role = fields.Str(required=True, validate=validate.OneOf(
        ["student", "company", "school", "admin"]))


@auth_bp.post("/login")
def login_route():
    """
    Login de usuário.
    ---
    tags: [Auth]
    parameters:
      - in: body
        schema:
          required: [email, password]
          properties:
            email: {type: string}
            password: {type: string}
    responses:
      200:
        description: Tokens JWT retornados
      401:
        description: Credenciais inválidas
    """
    try:
        data = LoginSchema().load(request.get_json(force=True) or {})
    except ValidationError as e:
        return jsonify({"error": e.messages}), 422

    try:
        result = login(data["email"], data["password"])
        return jsonify(result), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 401


@auth_bp.post("/register")
def register_route():
    """
    Cadastro de novo usuário.
    ---
    tags: [Auth]
    """
    try:
        data = RegisterSchema().load(request.get_json(force=True) or {})
    except ValidationError as e:
        return jsonify({"error": e.messages}), 422

    # Identifier e e-mail únicos
    if User.query.filter_by(identifier=data["identifier"]).first():
        return jsonify({"error": "RM/CNPJ já cadastrado."}), 409
    if User.query.filter_by(email=data["email"].lower()).first():
        return jsonify({"error": "E-mail já cadastrado."}), 409

    user = User(
        name=data["name"],
        identifier=data["identifier"],
        email=data["email"].lower(),
        phone=data.get("phone"),
        role=data["role"],
    )
    user.set_password(data["password"])
    db.session.add(user)
    db.session.commit()

    log_action("REGISTER", user_id=user.id, resource="User", resource_id=user.id)
    return jsonify({"message": "Usuário criado com sucesso.", "user": user.to_dict()}), 201


@auth_bp.post("/refresh")
@jwt_required(refresh=True)
def refresh_route():
    """Renova o access token. Requer refresh token."""
    user_id = get_jwt_identity()
    try:
        result = refresh_access(user_id)
        return jsonify(result), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 401


@auth_bp.get("/me")
@jwt_required()
def me():
    """Retorna o usuário autenticado."""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "Usuário não encontrado."}), 404
    return jsonify({"user": user.to_dict()}), 200


@auth_bp.post("/logout")
@jwt_required()
def logout_route():
    """Registra logout no log de auditoria."""
    user_id = get_jwt_identity()
    log_action("LOGOUT", user_id=user_id)
    return jsonify({"message": "Logout registrado."}), 200
