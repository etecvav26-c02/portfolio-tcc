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


def generate_password_reset_token(email: str, identifier: str = None) -> tuple[User, str]:
    """Valida o usuário e gera um token seguro com validade de 1 hora."""
    import itsdangerous
    from flask import current_app

    user = User.query.filter_by(email=email.lower().strip()).first()
    if not user:
        raise ValueError("Usuário não encontrado com este e-mail.")
    if not user.is_active:
        raise ValueError("Conta inativa. Entre em contato com a coordenação.")
    if identifier:
        import re
        clean_user = re.sub(r'\D', '', user.identifier or "")
        clean_input = re.sub(r'\D', '', identifier)
        if user.identifier.strip() != identifier.strip() and (not clean_input or clean_user != clean_input):
            raise ValueError("RM ou CNPJ não confere com o e-mail informado.")

    secret_key = current_app.config.get("SECRET_KEY", "estagify-dev-secret-key")
    serializer = itsdangerous.URLSafeTimedSerializer(secret_key)
    token = serializer.dumps({"user_id": user.id, "email": user.email}, salt="password-reset")
    return user, token


def reset_password(email: str, new_password: str, identifier: str = None, reset_token: str = None) -> User:
    """Redefine a senha verificando o identifier (RM/CNPJ) ou o token de recuperação."""
    import itsdangerous
    from flask import current_app
    from app import db

    user = User.query.filter_by(email=email.lower().strip()).first()
    if not user:
        raise ValueError("Usuário não encontrado com este e-mail.")
    if not user.is_active:
        raise ValueError("Conta inativa. Entre em contato com a coordenação.")

    verified = False

    # Validação via reset_token se informado
    if reset_token:
        secret_key = current_app.config.get("SECRET_KEY", "estagify-dev-secret-key")
        serializer = itsdangerous.URLSafeTimedSerializer(secret_key)
        try:
            payload = serializer.loads(reset_token, salt="password-reset", max_age=3600)
            if payload.get("user_id") == user.id and payload.get("email") == user.email:
                verified = True
        except (itsdangerous.BadSignature, itsdangerous.SignatureExpired):
            raise ValueError("Token de recuperação inválido ou expirado.")

    # Validação via RM/CNPJ se informado ou se token não foi usado
    if not verified and identifier:
        import re
        clean_user = re.sub(r'\D', '', user.identifier or "")
        clean_input = re.sub(r'\D', '', identifier)
        if user.identifier.strip() == identifier.strip() or (clean_input and clean_user == clean_input):
            verified = True
        else:
            raise ValueError("RM ou CNPJ informado não confere com os dados cadastrados.")

    if not verified:
        raise ValueError("Informe o RM/CNPJ correto ou forneça um token de recuperação válido.")

    if len(new_password) < 6:
        raise ValueError("A nova senha deve ter no mínimo 6 caracteres.")

    user.set_password(new_password)
    db.session.commit()

    log_action("PASSWORD_RESET", user_id=user.id, resource="User", resource_id=user.id,
               details="Senha redefinida com sucesso.")
    return user
