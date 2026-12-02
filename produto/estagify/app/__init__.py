"""
app/__init__.py — Application Factory do Estagify
"""
import os
from flask import Flask, jsonify
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flasgger import Swagger

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
limiter = Limiter(key_func=get_remote_address)
login_manager = LoginManager()


def create_app(config_object=None):
    # Serve templates from app/templates and static files from app/static
    app = Flask(__name__, template_folder="templates", static_folder="static")

    # Configuração
    if config_object is None:
        from config import get_config
        config_object = get_config()
    app.config.from_object(config_object)

    # Cria diretórios necessários
    os.makedirs(app.config.get("UPLOAD_FOLDER", "uploads"), exist_ok=True)
    os.makedirs(app.config.get("PDF_FOLDER", "pdfs"), exist_ok=True)
    os.makedirs(app.config.get("CERT_FOLDER", "certs"), exist_ok=True)

    # Inicializa extensões
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    limiter.init_app(app)
    CORS(app, origins="*", supports_credentials=True)

    # Login manager (for Jinja2 session-based auth)
    login_manager.login_view = "main.login_page"
    login_manager.init_app(app)

    # Swagger
    Swagger(app, template={
        "swagger": "2.0",
        "info": {
            "title": "Estagify API - Sistema de Gestão de Estágios",
            "description": (
                "Documentação técnica e interativa da API REST do Estagify.\n\n"
                "O Estagify gerencia todo o fluxo de estágios curriculares em conformidade com a "
                "Lei Federal nº 11.788/2008, contemplando cadastro institucional, relatórios periódicos, "
                "fluxo de aprovação em três níveis (Aluno, Empresa e Escola) e assinatura digital com "
                "garantia de integridade criptográfica (PAdES / SHA-256 / QR Code).\n\n"
                "**Autenticação:** Para testar endpoints protegidos, faça login em `/api/auth/login`, "
                "copie o `access_token` e clique no botão **Authorize** informando: `Bearer <seu_token>`."
            ),
            "version": "2.0.0",
            "contact": {
                "name": "Equipe de Desenvolvimento Estagify - TCC",
                "email": "suporte@estagify.com.br"
            },
            "license": {
                "name": "Projeto Acadêmico - ETEC / CPS"
            }
        },
        "tags": [
            {"name": "Auth", "description": "Autenticação, controle de sessão JWT e recuperação de senha"},
            {"name": "Relatórios", "description": "Criação, edição, tramitação e aprovação de relatórios de estágio"},
            {"name": "Assinaturas & Validação", "description": "Geração PAdES, assinatura criptográfica e validação de autenticidade via QR Code"},
            {"name": "Estágios", "description": "Gestão de termos de compromisso e status do estágio"},
            {"name": "Empresas", "description": "Cadastro e gerenciamento de empresas conveniadas"},
            {"name": "Instituições", "description": "Gestão de escolas, cursos e responsáveis acadêmicos"},
            {"name": "Usuários", "description": "Gerenciamento de contas e perfis de acesso"}
        ],
        "securityDefinitions": {
            "Bearer": {
                "type": "apiKey",
                "name": "Authorization",
                "in": "header",
                "description": "Token JWT. Exemplo de uso: `Bearer eyJhbGciOi...`"
            }
        },
    })

    # Registra blueprints
    from app.routes.auth import auth_bp
    from app.routes.users import users_bp
    from app.routes.companies import companies_bp
    from app.routes.institutions import institutions_bp
    from app.routes.internships import internships_bp
    from app.routes.reports import reports_bp
    from app.routes.signatures import signatures_bp
    from app.routes.notifications import notifications_bp
    from app.routes.admin_api import admin_api_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(users_bp, url_prefix="/api/users")
    app.register_blueprint(companies_bp, url_prefix="/api/companies")
    app.register_blueprint(institutions_bp, url_prefix="/api/institutions")
    app.register_blueprint(internships_bp, url_prefix="/api/internships")
    app.register_blueprint(reports_bp, url_prefix="/api/reports")
    app.register_blueprint(signatures_bp, url_prefix="/api/signatures")
    app.register_blueprint(notifications_bp, url_prefix="/api/notifications")
    app.register_blueprint(admin_api_bp, url_prefix="/api/admin")

    # Painel Flask-Admin
    from app.admin.views import setup_admin
    setup_admin(app)

    # Register HTML views (Jinja2 pages)
    try:
        from app.views.main import main_bp
        app.register_blueprint(main_bp)
    except Exception:
        # Views package may not yet exist during incremental migration
        pass

    # Cabeçalhos HTTP de Segurança (OWASP Security Headers)
    @app.after_request
    def set_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    # Tratamento de erros globais
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Recurso não encontrado"}), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        return jsonify({"error": "Método não permitido"}), 405

    @app.errorhandler(422)
    def unprocessable(e):
        return jsonify({"error": "Dados inválidos"}), 422

    @app.errorhandler(429)
    def too_many_requests(e):
        return jsonify({"error": "Muitas requisições. Tente novamente em breve."}), 429

    @app.errorhandler(500)
    def internal_error(e):
        db.session.rollback()
        return jsonify({"error": "Erro interno do servidor"}), 500

    # Callbacks JWT
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_data):
        return jsonify({"error": "Token expirado", "code": "token_expired"}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return jsonify({"error": "Token inválido", "code": "invalid_token"}), 401

    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return jsonify({"error": "Token ausente", "code": "authorization_required"}), 401

    @app.route("/api/health")
    def health():
        return jsonify({"status": "ok", "app": "Estagify API v1.0"})

    # Ensure database tables exist in non-testing environments
    try:
        if not app.config.get("TESTING"):
            with app.app_context():
                db.create_all()
    except Exception:
        pass

    return app
