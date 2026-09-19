"""
app/services/auth_service.py — Lógica de autenticação
"""
from flask_jwt_extended import create_access_token, create_refresh_token
from app.models import User
from app.services.audit_service import log_action


def login(email: str, password: str) -> dict:
    """Valida credenciais e retorna tokens JWT."""
    user = User.query.filter_by(email=email.lower().strip()).first()

    if not user or not user.check_password(password):
        log_action("LOGIN_FAILED", details=f"E-mail: {email}", success=False)
        raise ValueError("Credenciais inválidas.")

    if not user.is_active:
        log_action("LOGIN_BLOCKED", user_id=user.id, details="Conta inativa", success=False)
        raise ValueError("Conta inativa. Entre em contato com o suporte.")

    access_token = create_access_token(
        identity=user.id,
        additional_claims={"role": user.role, "name": user.name}
    )
    refresh_token = create_refresh_token(identity=user.id)

    log_action("LOGIN", user_id=user.id, resource="User", resource_id=user.id)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "user": user.to_dict(),
    }


def refresh_access(user_id: str) -> dict:
    """Renova o access token usando o refresh token."""
    user = User.query.get(user_id)
    if not user or not user.is_active:
        raise ValueError("Usuário não encontrado ou inativo.")

    access_token = create_access_token(
        identity=user.id,
        additional_claims={"role": user.role, "name": user.name}
    )
    return {"access_token": access_token}
