"""
app/auth/decorators.py — Decoradores para controle de acesso por perfil
"""
from functools import wraps
from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt


def roles_required(*roles):
    """
    Decorator que exige que o usuário autenticado tenha um dos papéis listados.
    Uso: @roles_required('admin', 'school')
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            user_role = claims.get("role", "")
            if user_role not in roles:
                return jsonify({
                    "error": "Acesso negado.",
                    "required_roles": list(roles),
                    "your_role": user_role,
                }), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def admin_required(fn):
    """Exige perfil de administrador."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        claims = get_jwt()
        if claims.get("role") != "admin":
            return jsonify({"error": "Acesso restrito a administradores."}), 403
        return fn(*args, **kwargs)
    return wrapper


def authenticated_required(fn):
    """
    Exige que o usuário esteja autenticado.
    Uso: @authenticated_required
    """
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            verify_jwt_in_request()
        except Exception:
            return jsonify({"error": "Autenticação necessária."}), 401
        return fn(*args, **kwargs)
    return wrapper


def specific_user_required(user_id_key):
    """
    Exige que o usuário autenticado seja o mesmo do recurso solicitado.
    Uso: @specific_user_required('user_id')
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            user_id = claims.get("user_id")
            if kwargs.get(user_id_key) != user_id:
                return jsonify({"error": "Acesso negado ao recurso solicitado."}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator