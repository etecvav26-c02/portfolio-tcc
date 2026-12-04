"""
app/routes/auth.py — Rotas de autenticação
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from marshmallow import Schema, fields, validate, ValidationError

from app import db
from app.models import User
from app.services.auth_service import (
    login, refresh_access, generate_password_reset_token, reset_password
)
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

        # Cria sessão Flask-Login para acesso ao painel Admin (/admin)
        from flask_login import login_user
        user_obj = User.query.get(result["user"]["id"])
        if user_obj:
            login_user(user_obj)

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

    # Proteção contra Escalada de Privilégios (Mass Assignment):
    # Apenas usuários com token de 'admin' podem criar perfis 'admin' ou 'school'
    if data["role"] in ("admin", "school"):
        from flask_jwt_extended import verify_jwt_in_request, get_jwt
        try:
            verify_jwt_in_request(optional=True)
            claims = get_jwt() or {}
            if claims.get("role") != "admin":
                return jsonify({
                    "error": "Acesso negado. A criação de contas com perfil administrativo ou escolar exige autorização de um administrador."
                }), 403
        except Exception:
            return jsonify({
                "error": "Acesso negado. A criação de contas com perfil administrativo ou escolar exige autorização de um administrador."
            }), 403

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


class ForgotPasswordSchema(Schema):
    email = fields.Email(required=True)
    identifier = fields.Str(load_default=None)


class ResetPasswordSchema(Schema):
    email = fields.Email(required=True)
    new_password = fields.Str(required=True, validate=validate.Length(min=6))
    identifier = fields.Str(load_default=None)
    reset_token = fields.Str(load_default=None)


@auth_bp.post("/forgot-password")
def forgot_password_route():
    """
    Solicita token de recuperação de senha com verificação de dados.
    ---
    tags: [Auth]
    parameters:
      - in: body
        schema:
          required: [email]
          properties:
            email: {type: string}
            identifier: {type: string}
    responses:
      200:
        description: Token de recuperação gerado com sucesso
      400:
        description: Dados inválidos ou usuário não encontrado
    """
    try:
        data = ForgotPasswordSchema().load(request.get_json(force=True) or {})
    except ValidationError as e:
        return jsonify({"error": e.messages}), 422

    try:
        user, token = generate_password_reset_token(data["email"], data.get("identifier"))
        return jsonify({
            "message": "Solicitação de recuperação processada com sucesso.",
            "user_id": user.id,
            "name": user.name,
            "reset_token": token,
        }), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@auth_bp.post("/reset-password")
def reset_password_route():
    """
    Redefine a senha do usuário informando RM/CNPJ ou token seguro.
    ---
    tags: [Auth]
    parameters:
      - in: body
        schema:
          required: [email, new_password]
          properties:
            email: {type: string}
            new_password: {type: string}
            identifier: {type: string}
            reset_token: {type: string}
    responses:
      200:
        description: Senha redefinida com sucesso
      400:
        description: Erro na validação
    """
    try:
        data = ResetPasswordSchema().load(request.get_json(force=True) or {})
    except ValidationError as e:
        return jsonify({"error": e.messages}), 422

    try:
        user = reset_password(
            email=data["email"],
            new_password=data["new_password"],
            identifier=data.get("identifier"),
            reset_token=data.get("reset_token")
        )
        return jsonify({
            "message": "Senha redefinida com sucesso! Você já pode entrar com sua nova senha.",
            "email": user.email
        }), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
