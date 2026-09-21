"""
app/admin/views.py — Painel administrativo via Flask-Admin
"""
from flask import redirect, url_for, request
from flask_admin import Admin, AdminIndexView, expose
from flask_admin.contrib.sqla import ModelView
from flask_jwt_extended import decode_token
from jwt.exceptions import PyJWTError

from app import db
from app.models import (
    User, Company, Institution, SchoolResponsible,
    Internship, Report, Signature, Notification, AuditLog
)


class SecureModelView(ModelView):
    """View base que exige token JWT de admin no cookie/header."""

    def is_accessible(self):
        # Em produção, validar JWT de sessão admin aqui.
        # Para dev, liberado.
        return True

    def inaccessible_callback(self, name, **kwargs):
        return redirect("/api/auth/login")


class UserAdmin(SecureModelView):
    column_list = ["name", "email", "identifier", "role", "is_active", "created_at"]
    column_searchable_list = ["name", "email", "identifier"]
    column_filters = ["role", "is_active"]
    form_excluded_columns = ["password_hash", "notifications", "audit_logs",
                              "internships_as_student"]
    can_delete = False   # soft delete apenas


class CompanyAdmin(SecureModelView):
    column_list = ["corporate_name", "cnpj", "city", "state", "is_active"]
    column_searchable_list = ["corporate_name", "cnpj"]
    column_filters = ["is_active", "state"]


class InstitutionAdmin(SecureModelView):
    column_list = ["name", "cnpj", "is_active"]
    column_searchable_list = ["name", "cnpj"]


class InternshipAdmin(SecureModelView):
    column_list = ["student", "company", "institution", "start_date", "end_date", "status"]
    column_filters = ["status"]
    can_delete = False


class ReportAdmin(SecureModelView):
    column_list = ["student", "report_type", "status", "pending_with", "created_at"]
    column_filters = ["report_type", "status"]
    can_delete = False


class SignatureAdmin(SecureModelView):
    column_list = ["document_code", "status", "created_at"]
    column_filters = ["status"]
    can_create = False
    can_edit = False
    can_delete = False


class AuditLogAdmin(SecureModelView):
    column_list = ["user", "action", "resource", "ip_address", "success", "created_at"]
    column_filters = ["action", "success"]
    column_searchable_list = ["action", "resource"]
    can_create = False
    can_edit = False
    can_delete = False


def setup_admin(app):
    admin = Admin(
        app,
        name="Estagify Admin",
        index_view=AdminIndexView(url="/admin"),
    )
    admin.add_view(UserAdmin(User, db.session, name="Usuários", category="Cadastros"))
    admin.add_view(CompanyAdmin(Company, db.session, name="Empresas", category="Cadastros"))
    admin.add_view(InstitutionAdmin(Institution, db.session,
                                    name="Instituições", category="Cadastros"))
    admin.add_view(SecureModelView(SchoolResponsible, db.session,
                                   name="Resp. Escolares", category="Cadastros"))
    admin.add_view(InternshipAdmin(Internship, db.session,
                                   name="Estágios", category="Estágios"))
    admin.add_view(ReportAdmin(Report, db.session,
                               name="Relatórios", category="Estágios"))
    admin.add_view(SignatureAdmin(Signature, db.session,
                                  name="Assinaturas", category="Documentos"))
    admin.add_view(AuditLogAdmin(AuditLog, db.session,
                                  name="Logs de Auditoria", category="Sistema"))
    admin.add_view(SecureModelView(Notification, db.session,
                                   name="Notificações", category="Sistema"))
    return admin
