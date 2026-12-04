"""
app/admin/views.py — Painel administrativo via Flask-Admin
"""
from flask import redirect, url_for, request
from flask_admin import Admin, AdminIndexView, expose
from flask_admin.contrib.sqla import ModelView
from flask_login import current_user
from markupsafe import Markup, escape

from app import db
from app.models import (
    User, Company, Institution, SchoolResponsible,
    Internship, Report, Signature, Notification, AuditLog
)


class SecureModelView(ModelView):
    """View base com controle de acesso rigoroso para administradores e equipe pedagógica."""

    def is_accessible(self):
        return current_user.is_authenticated and current_user.role in ("admin", "school")

    def inaccessible_callback(self, name, **kwargs):
        return redirect("/?show=login")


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


from markupsafe import Markup


class InternshipAdmin(SecureModelView):
    column_default_sort = ("created_at", True)
    column_list = ["student", "company", "institution", "start_date", "end_date", "status"]
    column_filters = ["status"]
    can_delete = False


class ReportAdmin(SecureModelView):
    column_default_sort = ("created_at", True)
    column_list = ["document_code", "student_name", "company_name", "report_type", "status", "created_at", "actions"]
    column_labels = {
        "document_code": "Código Doc",
        "student_name": "Aluno",
        "company_name": "Empresa",
        "report_type": "Tipo",
        "status": "Status",
        "created_at": "Data de Criação",
        "actions": "Ações / Validação"
    }
    column_filters = ["report_type", "status"]
    can_delete = False

    def _col_doc_code(view, context, model, name):
        if model.signature and model.signature.document_code:
            code = escape(model.signature.document_code)
            return Markup(f'<a href="/validar/{code}" target="_blank" style="display:inline-block;background:#1d3557;color:#fff;font-size:12px;padding:5px 10px;border-radius:4px;font-weight:700;text-decoration:none;letter-spacing:.3px"><i class="fa fa-qrcode mr-1"></i>{code}</a>')
        return Markup('<span class="text-muted small">Sem código</span>')

    def _col_student(view, context, model, name):
        if model.student:
            name_esc = escape(model.student.name)
            id_esc = escape(model.student.identifier or '')
            return Markup(f'<strong>{name_esc}</strong><br/><small class="text-muted">CPF/RM: {id_esc}</small>')
        return "-"

    def _col_company(view, context, model, name):
        if model.internship and model.internship.company:
            comp = model.internship.company
            return escape(comp.trade_name or comp.corporate_name or '-')
        return "-"

    def _col_status(view, context, model, name):
        status_map = {
            "signed": ('success', 'Assinado / Homologado'),
            "school_approved": ('info', 'Aprovado Escola'),
            "company_approved": ('primary', 'Aprovado Empresa'),
            "sent": ('warning', 'Aguardando Empresa'),
            "draft": ('secondary', 'Rascunho'),
            "company_rejected": ('danger', 'Revisão Empresa'),
            "school_rejected": ('danger', 'Revisão Escola'),
        }
        badge, label = status_map.get(model.status, ('secondary', model.status))
        return Markup(f'<span class="badge badge-{badge}" style="font-size:11px;padding:4px 8px">{label}</span>')

    def _col_type(view, context, model, name):
        type_map = {
            "initial": "Inicial",
            "partial": "Parcial",
            "final": "Final",
            "single": "Único",
        }
        return type_map.get(model.report_type, model.report_type.title())

    def _col_actions(view, context, model, name):
        links = []
        if model.signature and model.signature.document_code:
            code = model.signature.document_code
            links.append(f'<a href="/validar/{code}" target="_blank" class="btn btn-sm btn-outline-info mr-1" title="Validador Público"><i class="fa fa-shield"></i> Validar</a>')
        if model.pdf_path or (model.signature and model.signature.pdf_path):
            links.append(f'<a href="/admin/download-pdf/{model.id}" target="_blank" class="btn btn-sm btn-outline-danger" title="Baixar PDF"><i class="fa fa-file-pdf-o"></i> PDF</a>')
        return Markup(" ".join(links)) if links else Markup('<span class="text-muted small">-</span>')

    column_formatters = {
        "document_code": _col_doc_code,
        "student_name": _col_student,
        "company_name": _col_company,
        "status": _col_status,
        "report_type": _col_type,
        "actions": _col_actions,
    }


class SignatureAdmin(SecureModelView):
    column_default_sort = ("created_at", True)
    column_list = ["document_code", "student_name", "document_type", "status", "created_at", "actions"]
    column_labels = {
        "document_code": "Código do Documento",
        "student_name": "Aluno",
        "document_type": "Documento",
        "status": "Status",
        "created_at": "Emitido em",
        "actions": "Validação / Download"
    }
    column_filters = ["status"]
    can_create = False
    can_edit = False
    can_delete = False

    def _col_code(view, context, model, name):
        return Markup(f'<a href="/validar/{model.document_code}" target="_blank" class="badge badge-primary font-weight-bold" style="font-size:12px;padding:5px 8px"><i class="fa fa-qrcode mr-1"></i>{model.document_code}</a>')

    def _col_student(view, context, model, name):
        if model.internship and model.internship.student:
            return model.internship.student.name
        if model.report and model.report.student:
            return model.report.student.name
        return "-"

    def _col_type(view, context, model, name):
        if model.report:
            t = model.report.report_type
            t_name = {"initial": "Inicial", "partial": "Parcial", "final": "Final", "single": "Único"}.get(t, t)
            return f"Relatório {t_name}"
        return "Termo de Compromisso"

    def _col_status(view, context, model, name):
        badge = "success" if model.status == "signed" else "warning"
        label = "Assinado (PAdES)" if model.status == "signed" else model.status
        return Markup(f'<span class="badge badge-{badge}" style="font-size:11px;padding:4px 8px">{label}</span>')

    def _col_actions(view, context, model, name):
        links = [
            f'<a href="/validar/{model.document_code}" target="_blank" class="btn btn-sm btn-outline-info mr-1" title="Ver Validação"><i class="fa fa-shield"></i> Validar</a>'
        ]
        if model.pdf_path:
            links.append(f'<a href="/validar/{model.document_code}/pdf" target="_blank" class="btn btn-sm btn-outline-danger" title="Baixar PDF"><i class="fa fa-file-pdf-o"></i> PDF</a>')
        return Markup(" ".join(links))

    column_formatters = {
        "document_code": _col_code,
        "student_name": _col_student,
        "document_type": _col_type,
        "status": _col_status,
        "actions": _col_actions,
    }


class AuditLogAdmin(SecureModelView):
    column_default_sort = ("created_at", True)
    column_list = ["user", "action", "resource", "ip_address", "success", "created_at"]
    column_filters = ["action", "success"]
    column_searchable_list = ["action", "resource"]
    can_create = False
    can_edit = False
    can_delete = False


class CustomAdminIndexView(AdminIndexView):
    """View customizada da página inicial do Flask-Admin (/admin) com métricas globais e relatórios recentes."""

    def is_accessible(self):
        return current_user.is_authenticated and current_user.role in ("admin", "school")

    def inaccessible_callback(self, name, **kwargs):
        return redirect("/?show=login")

    @expose("/")
    def index(self):
        try:
            stats = {
                "users_count": db.session.query(User).count(),
                "students_count": db.session.query(User).filter_by(role="student").count(),
                "companies_count": db.session.query(Company).count(),
                "institutions_count": db.session.query(Institution).count(),
                "internships_count": db.session.query(Internship).count(),
                "internships_active": db.session.query(Internship).filter_by(status="active").count(),
                "reports_count": db.session.query(Report).count(),
                "signatures_count": db.session.query(Signature).count(),
                "audit_logs_count": db.session.query(AuditLog).count(),
            }
            latest_reports = Report.query.order_by(Report.created_at.desc()).limit(10).all()
            latest_signatures = Signature.query.order_by(Signature.created_at.desc()).limit(10).all()
        except Exception:
            stats = {
                "users_count": 0,
                "students_count": 0,
                "companies_count": 0,
                "institutions_count": 0,
                "internships_count": 0,
                "internships_active": 0,
                "reports_count": 0,
                "signatures_count": 0,
                "audit_logs_count": 0,
            }
            latest_reports = []
            latest_signatures = []
        return self.render("admin/index.html", stats=stats, latest_reports=latest_reports, latest_signatures=latest_signatures)


def setup_admin(app):
    admin = Admin(
        app,
        name="Estagify Admin",
        template_mode="bootstrap4",
        base_template="admin/master.html",
        index_view=CustomAdminIndexView(url="/admin", name="Painel", template="admin/index.html"),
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

