"""
app/models/__init__.py — Todos os modelos SQLAlchemy do Estagify
"""
import uuid
import hashlib
import hmac
import os
from datetime import datetime, timezone
from app import db
from flask_login import UserMixin


def generate_uuid():
    return str(uuid.uuid4())


def utcnow():
    return datetime.now(timezone.utc)


# ─────────────────────────────────────────
# ENUM-LIKE CONSTANTS
# ─────────────────────────────────────────
class UserRole:
    ADMIN = "admin"
    STUDENT = "student"
    COMPANY = "company"
    SCHOOL = "school"


class InternshipStatus:
    PENDING = "pending"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ReportType:
    INITIAL = "initial"
    PARTIAL = "partial"
    FINAL = "final"
    SINGLE = "single"


class ReportStatus:
    DRAFT = "draft"
    SENT = "sent"
    COMPANY_APPROVED = "company_approved"
    COMPANY_REJECTED = "company_rejected"
    SCHOOL_APPROVED = "school_approved"
    SCHOOL_REJECTED = "school_rejected"
    SIGNED = "signed"


class SignatureStatus:
    PENDING = "pending"
    SENT = "sent"
    SIGNED = "signed"
    FAILED = "failed"


# ─────────────────────────────────────────
# USUÁRIO
# ─────────────────────────────────────────
class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    name = db.Column(db.String(200), nullable=False)
    identifier = db.Column(db.String(14), unique=True, nullable=False, index=True)
    email = db.Column(db.String(200), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20))
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)       # admin/student/company/school
    photo_url = db.Column(db.String(500))
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    # Relacionamentos
    internships_as_student = db.relationship("Internship", foreign_keys="Internship.student_id", back_populates="student")
    notifications = db.relationship("Notification", back_populates="user", lazy="dynamic")
    audit_logs = db.relationship("AuditLog", back_populates="user", lazy="dynamic")

    def set_password(self, password: str):
        import bcrypt
        self.password_hash = bcrypt.hashpw(
            password.encode("utf-8"), bcrypt.gensalt(rounds=12)
        ).decode("utf-8")

    def check_password(self, password: str) -> bool:
        import bcrypt
        return bcrypt.checkpw(
            password.encode("utf-8"),
            self.password_hash.encode("utf-8")
        )

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "identifier": self.identifier,
            "email": self.email,
            "phone": self.phone,
            "role": self.role,
            "photo_url": self.photo_url,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f"<User {self.name} [{self.role}]>"


# ─────────────────────────────────────────
# EMPRESA
# ─────────────────────────────────────────
class Company(db.Model):
    __tablename__ = "companies"

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    corporate_name = db.Column(db.String(300), nullable=False)   # razão social
    trade_name = db.Column(db.String(300))                        # nome fantasia
    cnpj = db.Column(db.String(18), unique=True, nullable=False, index=True)
    address = db.Column(db.String(500))
    city = db.Column(db.String(100))
    state = db.Column(db.String(2))
    zip_code = db.Column(db.String(9))
    phone = db.Column(db.String(20))
    email = db.Column(db.String(200))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)

    # Usuário responsável pela empresa na plataforma
    responsible_user_id = db.Column(db.String(36), db.ForeignKey("users.id"))
    responsible_user = db.relationship("User", foreign_keys=[responsible_user_id])

    internships = db.relationship("Internship", back_populates="company")

    def to_dict(self):
        return {
            "id": self.id,
            "corporate_name": self.corporate_name,
            "trade_name": self.trade_name,
            "cnpj": self.cnpj,
            "address": self.address,
            "city": self.city,
            "state": self.state,
            "zip_code": self.zip_code,
            "phone": self.phone,
            "email": self.email,
            "is_active": self.is_active,
        }

    def __repr__(self):
        return f"<Company {self.corporate_name}>"


# ─────────────────────────────────────────
# INSTITUIÇÃO DE ENSINO
# ─────────────────────────────────────────
class Institution(db.Model):
    __tablename__ = "institutions"

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    name = db.Column(db.String(300), nullable=False)
    cnpj = db.Column(db.String(18), unique=True, nullable=False)
    address = db.Column(db.String(500))
    phone = db.Column(db.String(20))
    email = db.Column(db.String(200))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)

    responsibles = db.relationship("SchoolResponsible", back_populates="institution")
    internships = db.relationship("Internship", back_populates="institution")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "cnpj": self.cnpj,
            "address": self.address,
            "phone": self.phone,
            "email": self.email,
        }

    def __repr__(self):
        return f"<Institution {self.name}>"


# ─────────────────────────────────────────
# RESPONSÁVEL ESCOLAR
# ─────────────────────────────────────────
class SchoolResponsible(db.Model):
    __tablename__ = "school_responsibles"

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    name = db.Column(db.String(200), nullable=False)
    identifier = db.Column(db.String(14), unique=True, nullable=False)
    position = db.Column(db.String(100))       # cargo
    email = db.Column(db.String(200))
    user_id = db.Column(db.String(36), db.ForeignKey("users.id"))
    institution_id = db.Column(db.String(36), db.ForeignKey("institutions.id"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)

    user = db.relationship("User", foreign_keys=[user_id])
    institution = db.relationship("Institution", back_populates="responsibles")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "identifier": self.identifier,
            "position": self.position,
            "email": self.email,
            "institution_id": self.institution_id,
        }


# ─────────────────────────────────────────
# ESTÁGIO
# ─────────────────────────────────────────
class Internship(db.Model):
    __tablename__ = "internships"

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    student_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False)
    company_id = db.Column(db.String(36), db.ForeignKey("companies.id"), nullable=False)
    institution_id = db.Column(db.String(36), db.ForeignKey("institutions.id"), nullable=False)

    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    weekly_hours = db.Column(db.Integer, nullable=False)   # carga horária semanal
    total_hours = db.Column(db.Integer)                    # carga horária total
    sector = db.Column(db.String(200))                     # setor/departamento
    supervisor_name = db.Column(db.String(200))
    supervisor_cpf = db.Column(db.String(14))
    supervisor_role = db.Column(db.String(100))

    status = db.Column(db.String(30), default=InternshipStatus.PENDING, nullable=False, index=True)
    # Controle de aprovação
    company_approved_at = db.Column(db.DateTime(timezone=True))
    company_approved_by = db.Column(db.String(36), db.ForeignKey("users.id"))
    school_approved_at = db.Column(db.DateTime(timezone=True))
    school_approved_by = db.Column(db.String(36), db.ForeignKey("users.id"))

    observations = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    # Relacionamentos
    student = db.relationship("User", foreign_keys=[student_id], back_populates="internships_as_student")
    company = db.relationship("Company", back_populates="internships")
    institution = db.relationship("Institution", back_populates="internships")
    company_approver = db.relationship("User", foreign_keys=[company_approved_by])
    school_approver = db.relationship("User", foreign_keys=[school_approved_by])
    reports = db.relationship("Report", back_populates="internship", lazy="dynamic")
    history = db.relationship("InternshipHistory", back_populates="internship", order_by="InternshipHistory.created_at")
    signatures = db.relationship("Signature", back_populates="internship", lazy="dynamic")

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "company_id": self.company_id,
            "institution_id": self.institution_id,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "weekly_hours": self.weekly_hours,
            "total_hours": self.total_hours,
            "sector": self.sector,
            "supervisor_name": self.supervisor_name,
            "supervisor_cpf": self.supervisor_cpf,
            "supervisor_role": self.supervisor_role,
            "status": self.status,
            "observations": self.observations,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f"<Internship student={self.student_id} status={self.status}>"


# ─────────────────────────────────────────
# HISTÓRICO DO ESTÁGIO (linha do tempo)
# ─────────────────────────────────────────
class InternshipHistory(db.Model):
    __tablename__ = "internship_history"

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    internship_id = db.Column(db.String(36), db.ForeignKey("internships.id"), nullable=False, index=True)
    actor_id = db.Column(db.String(36), db.ForeignKey("users.id"))
    event = db.Column(db.String(300), nullable=False)        # ex.: "Relatório enviado"
    details = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)

    internship = db.relationship("Internship", back_populates="history")
    actor = db.relationship("User", foreign_keys=[actor_id])

    def to_dict(self):
        return {
            "id": self.id,
            "event": self.event,
            "details": self.details,
            "actor": self.actor.name if self.actor else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ─────────────────────────────────────────
# RELATÓRIO
# ─────────────────────────────────────────
class Report(db.Model):
    __tablename__ = "reports"

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    internship_id = db.Column(db.String(36), db.ForeignKey("internships.id"), nullable=False, index=True)
    student_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False)
    report_type = db.Column(db.String(20), nullable=False)   # initial/partial/final
    status = db.Column(db.String(30), default=ReportStatus.DRAFT, nullable=False, index=True)

    # Campos comuns
    period_start = db.Column(db.Date)
    period_end = db.Column(db.Date)
    observations = db.Column(db.Text)

    # Relatório inicial
    objectives = db.Column(db.Text)
    planned_activities = db.Column(db.Text)

    # Relatório parcial/final
    activities_summary = db.Column(db.Text)
    evaluation = db.Column(db.Text)
    final_considerations = db.Column(db.Text)

    # Aprovações
    company_approved_at = db.Column(db.DateTime(timezone=True))
    company_approved_by = db.Column(db.String(36), db.ForeignKey("users.id"))
    company_notes = db.Column(db.Text)

    school_approved_at = db.Column(db.DateTime(timezone=True))
    school_approved_by = db.Column(db.String(36), db.ForeignKey("users.id"))
    school_notes = db.Column(db.Text)

    # PDF gerado
    pdf_path = db.Column(db.String(500))
    pdf_generated_at = db.Column(db.DateTime(timezone=True))

    # Responsável pela pendência atual
    pending_with = db.Column(db.String(20))   # student/company/school/none

    sent_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    internship = db.relationship("Internship", back_populates="reports")
    student = db.relationship("User", foreign_keys=[student_id])
    company_approver = db.relationship("User", foreign_keys=[company_approved_by])
    school_approver = db.relationship("User", foreign_keys=[school_approved_by])
    daily_entries = db.relationship("DailyEntry", back_populates="report", cascade="all, delete-orphan")
    signature = db.relationship("Signature", back_populates="report", uselist=False)

    def to_dict(self):
        return {
            "id": self.id,
            "internship_id": self.internship_id,
            "student_id": self.student_id,
            "report_type": self.report_type,
            "status": self.status,
            "period_start": self.period_start.isoformat() if self.period_start else None,
            "period_end": self.period_end.isoformat() if self.period_end else None,
            "objectives": self.objectives,
            "planned_activities": self.planned_activities,
            "activities_summary": self.activities_summary,
            "evaluation": self.evaluation,
            "final_considerations": self.final_considerations,
            "observations": self.observations,
            "pending_with": self.pending_with,
            "company_notes": self.company_notes,
            "school_notes": self.school_notes,
            "pdf_path": self.pdf_path,
            "sent_at": self.sent_at.isoformat() if self.sent_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f"<Report {self.report_type} [{self.status}]>"


# ─────────────────────────────────────────
# REGISTRO DIÁRIO (dentro do relatório parcial)
# ─────────────────────────────────────────
class DailyEntry(db.Model):
    __tablename__ = "daily_entries"

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    report_id = db.Column(db.String(36), db.ForeignKey("reports.id"), nullable=False, index=True)
    entry_date = db.Column(db.Date, nullable=False)
    entry_time = db.Column(db.Time)
    exit_time = db.Column(db.Time)
    hours_worked = db.Column(db.Numeric(4, 2))
    activities = db.Column(db.Text, nullable=False)
    equipment_contact = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)

    report = db.relationship("Report", back_populates="daily_entries")

    def to_dict(self):
        return {
            "id": self.id,
            "entry_date": self.entry_date.isoformat() if self.entry_date else None,
            "entry_time": str(self.entry_time) if self.entry_time else None,
            "exit_time": str(self.exit_time) if self.exit_time else None,
            "hours_worked": float(self.hours_worked) if self.hours_worked else None,
            "activities": self.activities,
            "equipment_contact": self.equipment_contact,
        }


# ─────────────────────────────────────────
# ASSINATURA DIGITAL
# ─────────────────────────────────────────
class Signature(db.Model):
    """
    Assinatura digital baseada em criptografia PAdES via pyHanko e HMAC-SHA256.
    """
    __tablename__ = "signatures"

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    internship_id = db.Column(db.String(36), db.ForeignKey("internships.id"), nullable=False, index=True)
    report_id = db.Column(db.String(36), db.ForeignKey("reports.id"), unique=True)

    # Identificação do documento
    document_code = db.Column(db.String(64), unique=True, nullable=False)  # código único

    # Hash criptográfico do conteúdo do PDF
    document_hash = db.Column(db.String(128), nullable=False)   # SHA-256 do PDF

    # HMAC de autenticidade (assinatura de fato)
    hmac_signature = db.Column(db.String(128))

    # Quem assinou e quando
    signed_by_student_at = db.Column(db.DateTime(timezone=True))
    signed_by_company_at = db.Column(db.DateTime(timezone=True))
    signed_by_school_at = db.Column(db.DateTime(timezone=True))

    status = db.Column(db.String(30), default=SignatureStatus.PENDING, nullable=False)
    pdf_path = db.Column(db.String(500))       # PDF assinado final
    validation_url = db.Column(db.String(500)) # URL para validação pública

    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    internship = db.relationship("Internship", back_populates="signatures")
    report = db.relationship("Report", back_populates="signature")

    @staticmethod
    def compute_hash(pdf_bytes: bytes) -> str:
        """SHA-256 do conteúdo do PDF."""
        return hashlib.sha256(pdf_bytes).hexdigest()

    @staticmethod
    def compute_hmac(document_code: str, document_hash: str, secret: str) -> str:
        """HMAC-SHA256 para autenticar a assinatura."""
        message = f"{document_code}:{document_hash}".encode("utf-8")
        return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()

    @staticmethod
    def verify_hmac(document_code: str, document_hash: str, signature: str, secret: str) -> bool:
        expected = Signature.compute_hmac(document_code, document_hash, secret)
        return hmac.compare_digest(expected, signature)

    def to_dict(self):
        return {
            "id": self.id,
            "document_code": self.document_code,
            "document_hash": self.document_hash,
            "status": self.status,
            "signed_by_student_at": self.signed_by_student_at.isoformat() if self.signed_by_student_at else None,
            "signed_by_company_at": self.signed_by_company_at.isoformat() if self.signed_by_company_at else None,
            "signed_by_school_at": self.signed_by_school_at.isoformat() if self.signed_by_school_at else None,
            "validation_url": self.validation_url,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ─────────────────────────────────────────
# NOTIFICAÇÃO
# ─────────────────────────────────────────
class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.String(50))  # report_sent/approved/rejected/signed/deadline
    related_id = db.Column(db.String(36))          # id do estágio/relatório relacionado
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)

    user = db.relationship("User", back_populates="notifications")

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "message": self.message,
            "notification_type": self.notification_type,
            "related_id": self.related_id,
            "is_read": self.is_read,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ─────────────────────────────────────────
# LOG DE AUDITORIA
# ─────────────────────────────────────────
class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id"), index=True)
    action = db.Column(db.String(100), nullable=False)     # LOGIN/CREATE_REPORT/APPROVE/etc.
    resource = db.Column(db.String(100))                   # ex.: "Report", "Internship"
    resource_id = db.Column(db.String(36))
    details = db.Column(db.Text)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.String(300))
    success = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)

    user = db.relationship("User", back_populates="audit_logs")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "user_name": self.user.name if self.user else None,
            "action": self.action,
            "resource": self.resource,
            "resource_id": self.resource_id,
            "details": self.details,
            "ip_address": self.ip_address,
            "success": self.success,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
