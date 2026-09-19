"""
tests/test_full_flow.py — Testes de integração do Estagify
Cobre: auth, usuários, empresas, estágios, relatórios, PDF e assinatura digital.
"""
import io
import json
import pytest

from config import TestingConfig
from app import create_app, db
from app.models import (
    User, Company, Institution, SchoolResponsible,
    Internship, Report, Signature, InternshipStatus, ReportStatus
)


@pytest.fixture(scope="module")
def app():
    app = create_app(TestingConfig)
    app.config["TESTING"] = True
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


@pytest.fixture(autouse=True)
def clean_session(app):
    """Garante rollback de qualquer transação pendente entre testes."""
    yield
    with app.app_context():
        db.session.rollback()


@pytest.fixture(scope="module")
def client(app):
    return app.test_client()


@pytest.fixture(scope="module")
def seeded(app):
    """Seed: cria usuários, empresa e instituição para os testes."""
    with app.app_context():
        # Admin
        admin = User(name="Admin Estagify", identifier="00000000000",
                     email="admin@estagify.com", role="admin")
        admin.set_password("admin123")

        # Aluno
        student = User(name="João Silva", identifier="12345678901",
                       email="joao@aluno.com", role="student")
        student.set_password("senha123")

        # Empresa
        company_user = User(name="Supervisor Tech", identifier="98765432100",
                            email="supervisor@techcorp.com", role="company")
        company_user.set_password("senha123")

        # Escola
        school_user = User(name="Coord. Escolar", identifier="11122233344",
                           email="coord@etec.com", role="school")
        school_user.set_password("senha123")

        db.session.add_all([admin, student, company_user, school_user])
        db.session.flush()

        # Empresa
        company = Company(
            corporate_name="TechCorp Soluções Ltda",
            cnpj="12.345.678/0001-90",
            city="Jundiaí", state="SP",
            email="rh@techcorp.com",
            responsible_user_id=company_user.id,
        )
        db.session.add(company)

        # Instituição
        institution = Institution(
            name="ETEC Vasco Antônio Venchiarutti",
            cnpj="99.888.777/0001-11",
            address="R. Exemplo, 100 — Jundiaí/SP",
            email="secretaria@etevav.com",
        )
        db.session.add(institution)
        db.session.flush()

        # Responsável escolar
        resp = SchoolResponsible(
            name="Coord. Escolar",
            identifier="11122233344",
            position="Coordenador de Estágios",
            email="coord@etec.com",
            user_id=school_user.id,
            institution_id=institution.id,
        )
        db.session.add(resp)
        db.session.commit()

        return {
            "admin_id": admin.id,
            "student_id": student.id,
            "company_user_id": company_user.id,
            "school_user_id": school_user.id,
            "company_id": company.id,
            "institution_id": institution.id,
        }


def post_json(client, url, data, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return client.post(url, data=json.dumps(data), headers=headers)


def get_json(client, url, token=None):
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return client.get(url, headers=headers)


# ══════════════════════════════════════════
# 1 — AUTENTICAÇÃO
# ══════════════════════════════════════════
class TestAuth:

    def test_login_student(self, client, seeded):
        r = post_json(client, "/api/auth/login",
                      {"email": "joao@aluno.com", "password": "senha123"})
        assert r.status_code == 200, r.data
        body = r.get_json()
        assert "access_token" in body
        assert body["user"]["role"] == "student"
        TestAuth.student_token = body["access_token"]

    def test_login_company(self, client, seeded):
        r = post_json(client, "/api/auth/login",
                      {"email": "supervisor@techcorp.com", "password": "senha123"})
        assert r.status_code == 200
        TestAuth.company_token = r.get_json()["access_token"]

    def test_login_school(self, client, seeded):
        r = post_json(client, "/api/auth/login",
                      {"email": "coord@etec.com", "password": "senha123"})
        assert r.status_code == 200
        TestAuth.school_token = r.get_json()["access_token"]

    def test_login_admin(self, client, seeded):
        r = post_json(client, "/api/auth/login",
                      {"email": "admin@estagify.com", "password": "admin123"})
        assert r.status_code == 200
        TestAuth.admin_token = r.get_json()["access_token"]

    def test_login_wrong_password(self, client, seeded):
        r = post_json(client, "/api/auth/login",
                      {"email": "joao@aluno.com", "password": "errada"})
        assert r.status_code == 401

    def test_me(self, client, seeded):
        r = get_json(client, "/api/auth/me", TestAuth.student_token)
        assert r.status_code == 200
        assert r.get_json()["user"]["email"] == "joao@aluno.com"

    def test_protected_without_token(self, client):
        r = get_json(client, "/api/auth/me")
        assert r.status_code == 401

    def test_register_duplicate_cpf(self, client, seeded):
        r = post_json(client, "/api/auth/register", {
            "name": "Outro", "identifier": "12345678901",
            "email": "outro@test.com", "password": "senha123", "role": "student"
        })
        assert r.status_code == 409


# ══════════════════════════════════════════
# 2 — ESTÁGIO — CRIAÇÃO E APROVAÇÃO
# ══════════════════════════════════════════
class TestInternship:
    internship_id = None

    def test_create_internship(self, client, seeded):
        r = post_json(client, "/api/internships/", {
            "company_id": seeded["company_id"],
            "institution_id": seeded["institution_id"],
            "start_date": "2026-03-01",
            "end_date": "2026-08-31",
            "weekly_hours": 20,
            "sector": "Desenvolvimento de Software",
            "supervisor_name": "Supervisor Tech",
            "supervisor_cpf": "98765432100",
            "supervisor_role": "Gerente de TI",
        }, TestAuth.student_token)
        assert r.status_code == 201, r.data
        body = r.get_json()
        assert body["internship"]["status"] == "pending"
        TestInternship.internship_id = body["internship"]["id"]

    def test_student_cannot_approve(self, client, seeded):
        r = post_json(client,
                      f"/api/internships/{TestInternship.internship_id}/approve",
                      {}, TestAuth.student_token)
        assert r.status_code == 403

    def test_company_approves(self, client, seeded):
        r = post_json(client,
                      f"/api/internships/{TestInternship.internship_id}/approve",
                      {"notes": "Aprovado pela empresa."}, TestAuth.company_token)
        assert r.status_code == 200
        assert r.get_json()["internship"]["status"] == "under_review"

    def test_school_approves_and_generates_term(self, client, seeded, app):
        r = post_json(client,
                      f"/api/internships/{TestInternship.internship_id}/approve",
                      {"notes": "Aprovado pela escola."}, TestAuth.school_token)
        assert r.status_code == 200, r.data
        data = r.get_json()
        assert data["internship"]["status"] == "active"

        # Verifica se o Termo de Compromisso foi gerado
        with app.app_context():
            sig = Signature.query.filter_by(
                internship_id=TestInternship.internship_id).first()
            assert sig is not None
            assert sig.document_hash is not None
            assert len(sig.document_hash) == 64  # SHA-256 hex
            print(f"\n   📄 Termo gerado — código: {sig.document_code}")
            print(f"   🔑 Hash SHA-256: {sig.document_hash[:32]}...")
            print(f"   📍 PDF: {sig.pdf_path}")

    def test_get_history(self, client, seeded):
        r = get_json(client,
                     f"/api/internships/{TestInternship.internship_id}/history",
                     TestAuth.student_token)
        assert r.status_code == 200
        history = r.get_json()["history"]
        assert len(history) >= 3  # criado + empresa + escola
        print(f"\n   📋 Histórico ({len(history)} eventos):")
        for h in history:
            print(f"      {h['created_at'][:10]} — {h['event']}")


# ══════════════════════════════════════════
# 3 — RELATÓRIO INICIAL
# ══════════════════════════════════════════
class TestReports:
    report_id = None

    def test_create_initial_report(self, client, seeded):
        r = post_json(client, "/api/reports/", {
            "internship_id": TestInternship.internship_id,
            "report_type": "initial",
            "period_start": "2026-03-01",
            "period_end": "2026-03-31",
            "objectives": "Desenvolver habilidades em Python e Flask.",
            "planned_activities": "Desenvolvimento de APIs REST, testes unitários e documentação.",
            "observations": "Primeiro mês de estágio.",
        }, TestAuth.student_token)
        assert r.status_code == 201, r.data
        TestReports.report_id = r.get_json()["report"]["id"]
        assert r.get_json()["report"]["status"] == "draft"

    def test_submit_report(self, client, seeded):
        r = post_json(client,
                      f"/api/reports/{TestReports.report_id}/submit",
                      {}, TestAuth.student_token)
        assert r.status_code == 200
        assert r.get_json()["report"]["status"] == "sent"
        assert r.get_json()["report"]["pending_with"] == "company"

    def test_company_approves_report(self, client, seeded):
        r = post_json(client,
                      f"/api/reports/{TestReports.report_id}/approve",
                      {"notes": "Atividades bem descritas."}, TestAuth.company_token)
        assert r.status_code == 200
        data = r.get_json()["report"]
        assert data["status"] == "company_approved"
        assert data["pending_with"] == "school"

    def test_school_approves_report_and_signs(self, client, seeded, app):
        r = post_json(client,
                      f"/api/reports/{TestReports.report_id}/approve",
                      {"notes": "Relatório satisfatório."}, TestAuth.school_token)
        assert r.status_code == 200, r.data
        data = r.get_json()["report"]
        assert data["status"] == "signed"

        # Confirma assinatura no banco
        with app.app_context():
            report = Report.query.get(TestReports.report_id)
            assert report.signature is not None
            sig = report.signature
            print(f"\n   🔏 Relatório inicial assinado!")
            print(f"   📄 Código: {sig.document_code}")
            print(f"   🔑 Hash: {sig.document_hash[:32]}...")
            print(f"   ✅ Status: {sig.status}")

    def test_download_pdf(self, client, seeded, app):
        r = get_json(client,
                     f"/api/reports/{TestReports.report_id}/pdf",
                     TestAuth.student_token)
        assert r.status_code == 200, r.data
        assert r.content_type == "application/pdf"
        pdf_bytes = r.data
        assert pdf_bytes[:4] == b"%PDF"
        print(f"\n   📥 PDF baixado com sucesso — {len(pdf_bytes):,} bytes")


# ══════════════════════════════════════════
# 4 — RELATÓRIO PARCIAL (com registros diários)
# ══════════════════════════════════════════
class TestPartialReport:
    report_id = None

    def test_create_partial_report(self, client, seeded):
        r = post_json(client, "/api/reports/", {
            "internship_id": TestInternship.internship_id,
            "report_type": "partial",
            "period_start": "2026-04-01",
            "period_end": "2026-04-30",
            "activities_summary": "Implementação do módulo de autenticação e testes.",
            "observations": "Período produtivo.",
            "daily_entries": [
                {
                    "entry_date": "2026-04-07",
                    "entry_time": "08:00",
                    "exit_time": "12:00",
                    "hours_worked": 4.0,
                    "activities": "Reunião de alinhamento e configuração do ambiente.",
                    "equipment_contact": "Notebook Dell, VS Code",
                },
                {
                    "entry_date": "2026-04-08",
                    "entry_time": "08:00",
                    "exit_time": "17:00",
                    "hours_worked": 8.0,
                    "activities": "Desenvolvimento da API de autenticação JWT.",
                    "equipment_contact": "Servidor Linux, PostgreSQL",
                },
                {
                    "entry_date": "2026-04-09",
                    "entry_time": "08:00",
                    "exit_time": "17:00",
                    "hours_worked": 8.0,
                    "activities": "Testes unitários e documentação Swagger.",
                    "equipment_contact": "pytest, Postman",
                },
            ],
        }, TestAuth.student_token)
        assert r.status_code == 201, r.data
        data = r.get_json()["report"]
        TestPartialReport.report_id = data["id"]

    def test_full_partial_approval_flow(self, client, seeded, app):
        rid = TestPartialReport.report_id

        # Submit
        r = post_json(client, f"/api/reports/{rid}/submit", {}, TestAuth.student_token)
        assert r.status_code == 200

        # Empresa aprova
        r = post_json(client, f"/api/reports/{rid}/approve",
                      {"notes": "OK"}, TestAuth.company_token)
        assert r.status_code == 200

        # Escola aprova + PDF gerado
        r = post_json(client, f"/api/reports/{rid}/approve",
                      {"notes": "Aprovado."}, TestAuth.school_token)
        assert r.status_code == 200, r.data

        # Baixa PDF parcial
        r = get_json(client, f"/api/reports/{rid}/pdf", TestAuth.student_token)
        assert r.status_code == 200
        assert r.data[:4] == b"%PDF"

        with app.app_context():
            report = Report.query.get(rid)
            daily = report.daily_entries
            assert len(daily) == 3
            total_h = sum(float(d.hours_worked or 0) for d in daily)
            print(f"\n   📊 Relatório parcial — {len(daily)} registros diários, "
                  f"{total_h:.0f}h totais")
            print(f"   📥 PDF parcial: {len(r.data):,} bytes")


class TestSingleReport:
    report_id = None

    def test_create_single_report(self, client, seeded):
        r = post_json(client, "/api/reports/", {
            "internship_id": TestInternship.internship_id,
            "report_type": "single",
            "period_start": "2024-02-01",
            "period_end": "2024-08-01",
            "planned_activities": "Desenvolvimento fullstack do projeto TCC",
            "activities_summary": "Desenvolvimento do frontend e backend com integração PyHanko",
            "evaluation": "Desempenho excelente",
            "final_considerations": "Estágio concluído com grande aprendizado",
        }, TestAuth.student_token)
        assert r.status_code == 201
        TestSingleReport.report_id = r.get_json()["report"]["id"]

    def test_full_single_approval_flow(self, client, seeded, app):
        rid = TestSingleReport.report_id
        r = post_json(client, f"/api/reports/{rid}/submit", {}, TestAuth.student_token)
        assert r.status_code == 200

        r = post_json(client, f"/api/reports/{rid}/approve", {"notes": "OK"}, TestAuth.company_token)
        assert r.status_code == 200

        r = post_json(client, f"/api/reports/{rid}/approve", {"notes": "Aprovado."}, TestAuth.school_token)
        assert r.status_code == 200, r.data

        r = get_json(client, f"/api/reports/{rid}/pdf", TestAuth.student_token)
        assert r.status_code == 200
        assert r.data[:4] == b"%PDF"


# ══════════════════════════════════════════
# 5 — VALIDAÇÃO DO DOCUMENTO
# ══════════════════════════════════════════
class TestValidation:

    def test_validate_document(self, client, seeded, app):
        with app.app_context():
            sig = Signature.query.first()
            assert sig is not None

        code = sig.document_code
        r = client.get(f"/api/signatures/validate/{code}")
        assert r.status_code == 200
        body = r.get_json()
        assert body["valid"] is True
        print(f"\n   ✅ Validação pública: {body['message']}")

    def test_validate_wrong_hash(self, client, seeded, app):
        with app.app_context():
            sig = Signature.query.first()
        r = client.get(
            f"/api/signatures/validate/{sig.document_code}?hash=hashfalsificado123")
        body = r.get_json()
        assert body["valid"] is False
        print(f"\n   🔒 Detecção de adulteração: {body['message']}")

    def test_validate_nonexistent(self, client):
        r = client.get("/api/signatures/validate/CODIGO-INEXISTENTE")
        assert r.status_code == 404


# ══════════════════════════════════════════
# 6 — NOTIFICAÇÕES
# ══════════════════════════════════════════
class TestNotifications:

    def test_list_notifications(self, client, seeded):
        r = get_json(client, "/api/notifications/", TestAuth.student_token)
        assert r.status_code == 200
        body = r.get_json()
        print(f"\n   🔔 Notificações do aluno: {body['unread_count']} não lidas")
        for n in body["notifications"][:3]:
            print(f"      [{n['notification_type']}] {n['title']}")

    def test_mark_all_read(self, client, seeded):
        r = client.post("/api/notifications/read-all",
                        headers={"Authorization": f"Bearer {TestAuth.student_token}"})
        assert r.status_code == 200

        r = get_json(client, "/api/notifications/?unread=true", TestAuth.student_token)
        assert r.get_json()["unread_count"] == 0


# ══════════════════════════════════════════
# 7 — PAINEL ADMIN
# ══════════════════════════════════════════
class TestAdmin:

    def test_dashboard(self, client, seeded):
        r = get_json(client, "/api/admin/dashboard", TestAuth.admin_token)
        assert r.status_code == 200
        body = r.get_json()
        assert body["internships"]["total"] >= 1
        assert body["reports"]["total"] >= 2
        print(f"\n   📊 Dashboard: {body['users']['total']} usuários, "
              f"{body['internships']['total']} estágios, "
              f"{body['reports']['total']} relatórios")

    def test_logs(self, client, seeded):
        r = get_json(client, "/api/admin/logs", TestAuth.admin_token)
        assert r.status_code == 200
        logs = r.get_json()["logs"]
        assert len(logs) > 0
        print(f"\n   📋 Audit logs: {len(logs)} entradas")
        for l in logs[:4]:
            print(f"      {l['action']} — {l['user_name']} — {l['created_at'][:10]}")

    def test_non_admin_blocked(self, client, seeded):
        r = get_json(client, "/api/admin/dashboard", TestAuth.student_token)
        assert r.status_code == 403

    def test_health(self, client):
        r = client.get("/api/health")
        assert r.status_code == 200
        assert r.get_json()["status"] == "ok"


# ══════════════════════════════════════════
# 8 — PDF DIRETO (gerador isolado)
# ══════════════════════════════════════════
class TestPDFGenerator:

    def test_generate_commitment_term_pdf(self, app):
        import os
        from app.pdf.generator import PDFGenerator
        with app.app_context():
            gen = PDFGenerator(pdf_folder=app.config.get("PDF_FOLDER", "pdfs"))
            data = {
                "internship_id": "test-1234-abcd",
                "student_name": "João Silva",
                "student_cpf": "123.456.789-01",
                "company_name": "TechCorp Soluções Ltda",
                "company_cnpj": "12.345.678/0001-90",
                "institution_name": "ETEC Vasco A. Venchiarutti",
                "institution_cnpj": "99.888.777/0001-11",
                "start_date": "01/03/2026",
                "end_date": "31/08/2026",
                "weekly_hours": 20,
                "total_hours": 520,
                "sector": "Desenvolvimento de Software",
                "supervisor_name": "Supervisor Tech",
                "supervisor_cpf": "987.654.321-00",
                "supervisor_role": "Gerente de TI",
                "school_responsible": "Coord. Escolar",
                "school_responsible_cpf": "111.222.333-44",
                "student_sign_date": "01/03/2026",
                "company_sign_date": "01/03/2026",
                "school_sign_date": "01/03/2026",
            }
            path, pdf_bytes = gen.generate_commitment_term(data)
            assert os.path.exists(path)
            assert pdf_bytes[:4] == b"%PDF"
            print(f"\n   📄 Termo de Compromisso — {len(pdf_bytes):,} bytes → {path}")

    def test_generate_partial_pdf_with_entries(self, app):
        from app.pdf.generator import PDFGenerator
        with app.app_context():
            gen = PDFGenerator(pdf_folder=app.config.get("PDF_FOLDER", "pdfs"))
            data = {
                "report_id": "rep-abcd-1234",
                "student_name": "João A. Marini",
                "student_cpf": "123.456.789-01",
                "company_name": "TechCorp Soluções Ltda",
                "company_cnpj": "12.345.678/0001-90",
                "institution_name": "ETEC Vasco A. Venchiarutti",
                "institution_cnpj": "99.888.777/0001-11",
                "period_start": "01/04/2026",
                "period_end": "30/04/2026",
                "activities_summary": "Desenvolvimento do backend Estagify.",
                "observations": "",
                "supervisor_name": "Supervisor Tech",
                "supervisor_cpf": "987.654.321-00",
                "school_responsible": "Coord. Escolar",
                "school_responsible_cpf": "111.222.333-44",
                "student_sign_date": "30/04/2026",
                "company_sign_date": "30/04/2026",
                "school_sign_date": "30/04/2026",
                "sent_at": "30/04/2026",
                "daily_entries": [
                    {"entry_date": "07/04/2026", "entry_time": "08:00",
                     "exit_time": "17:00", "hours_worked": 8.0,
                     "activities": "Desenvolvimento de APIs Flask"},
                    {"entry_date": "08/04/2026", "entry_time": "08:00",
                     "exit_time": "17:00", "hours_worked": 8.0,
                     "activities": "Testes unitários com pytest"},
                ],
            }
            path, pdf_bytes = gen.generate_partial_report(data)
            assert pdf_bytes[:4] == b"%PDF"
            print(f"\n   📊 Relatório Parcial — {len(pdf_bytes):,} bytes → {path}")

    def test_hmac_signature_integrity(self, app):
        """Verifica que a assinatura HMAC detecta qualquer alteração."""
        from app.models import Signature as SigModel
        import hashlib, hmac, os

        secret = "test-secret"
        pdf_content = b"%PDF-1.4 documento de teste estagify"
        doc_code = "TC-ABCD1234"
        doc_hash = hashlib.sha256(pdf_content).hexdigest()

        # Assina
        message = f"{doc_code}:{doc_hash}".encode()
        signature = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()

        # Verifica original — deve ser válido
        msg_orig = f"{doc_code}:{doc_hash}".encode()
        expected = hmac.new(secret.encode(), msg_orig, hashlib.sha256).hexdigest()
        assert hmac.compare_digest(expected, signature), "Assinatura original deve ser válida"

        # Documento adulterado — hash diferente
        tampered = pdf_content + b" ADULTERADO"
        tampered_hash = hashlib.sha256(tampered).hexdigest()
        msg_tampered = f"{doc_code}:{tampered_hash}".encode()
        expected_tampered = hmac.new(secret.encode(), msg_tampered, hashlib.sha256).hexdigest()
        assert not hmac.compare_digest(expected_tampered, signature), \
            "Assinatura de documento adulterado NÃO deve bater"

        print(f"\n   🔒 HMAC-SHA256 — integridade verificada.")
        print(f"   ✅ Original: válido | ❌ Adulterado: inválido")

    def test_preview_has_no_signatures(self, client, seeded, app):
        """Verifica que o PDF de prévia não contém nenhum selo/texto de 'ASSINADO DIGITALMENTE'."""
        from pyhanko.pdf_utils.reader import PdfFileReader
        def _extract_pdf_text(pdf_bytes):
            reader = PdfFileReader(io.BytesIO(pdf_bytes))
            all_text = b""
            for page_ref in reader.root['/Pages']['/Kids']:
                p = page_ref.get_object()
                contents = p.get('/Contents')
                if contents:
                    c_obj = contents.get_object()
                    if hasattr(c_obj, 'data'):
                        all_text += c_obj.data
            return all_text

        payload = {
            "internship_id": TestInternship.internship_id,
            "report_type": "partial",
            "period_start": "2026-06-01",
            "period_end": "2026-06-30",
            "student_name": "Estudante Teste Preview",
            "student_cpf": "123.456.789-00",
            "daily_entries": [
                {"entry_date": "2026-06-02", "entry_time": "08:00", "exit_time": "17:00", "hours_worked": 8, "activities": "Teste"}
            ]
        }
        r = client.post("/api/reports/preview-draft", json=payload, headers={"Authorization": f"Bearer {TestAuth.student_token}"})
        assert r.status_code == 200
        assert r.data[:4] == b"%PDF"
        # O selo visual 'ASSINADO DIGITALMENTE' não deve estar presente no PDF de prévia
        text_draft = _extract_pdf_text(r.data)
        assert b"ASSINADO DIGITALMENTE" not in text_draft

    def test_student_submit_with_custom_identification(self, client, seeded, app):
        """Verifica que o aluno pode preencher e confirmar seus dados ao assinar/enviar o relatório."""
        # Cria rascunho
        create_res = post_json(client, "/api/reports/", {
            "internship_id": TestInternship.internship_id,
            "report_type": "partial",
            "period_start": "2026-07-01",
            "period_end": "2026-07-31",
            "activities_summary": "Atividades de desenvolvimento",
            "daily_entries": []
        }, TestAuth.student_token)
        assert create_res.status_code == 201
        new_report_id = create_res.get_json()["report"]["id"]

        # Envia preenchendo os dados do signatário
        sub_res = post_json(client, f"/api/reports/{new_report_id}/submit", {
            "student_name": "Aluno Nome Atualizado",
            "student_cpf": "999.888.777-66",
            "observations": "Observações do aluno ao submeter"
        }, TestAuth.student_token)
        assert sub_res.status_code == 200

        with app.app_context():
            rep = Report.query.get(new_report_id)
            assert rep.status == ReportStatus.SENT
            assert rep.observations == "Observações do aluno ao submeter"
            assert rep.student.name == "Aluno Nome Atualizado"
            assert rep.student.identifier == "999.888.777-66"

    def test_progressive_signatures_lifecycle(self, client, seeded, app):
        """Verifica que as assinaturas aparecem progressivamente no PDF conforme o estágio do processo."""
        from pyhanko.pdf_utils.reader import PdfFileReader
        def _extract_pdf_text(pdf_bytes):
            reader = PdfFileReader(io.BytesIO(pdf_bytes))
            all_text = b""
            for page_ref in reader.root['/Pages']['/Kids']:
                p = page_ref.get_object()
                contents = p.get('/Contents')
                if contents:
                    c_obj = contents.get_object()
                    if hasattr(c_obj, 'data'):
                        all_text += c_obj.data
            return all_text

        # 1. Cria rascunho
        c = post_json(client, "/api/reports/", {
            "internship_id": TestInternship.internship_id,
            "report_type": "partial",
            "period_start": "2026-08-01",
            "period_end": "2026-08-31",
            "activities_summary": "Atividades progressivas",
            "daily_entries": []
        }, TestAuth.student_token)
        rep_id = c.get_json()["report"]["id"]

        # 1a. Consulta em rascunho (DRAFT) -> nenhuma assinatura
        r_draft = client.get(f"/api/reports/{rep_id}/pdf?view=inline", headers={"Authorization": f"Bearer {TestAuth.student_token}"})
        assert r_draft.status_code == 200
        text_draft = _extract_pdf_text(r_draft.data)
        assert b"ASSINADO DIGITALMENTE" not in text_draft

        # 2. Aluno assina e envia -> status SENT
        s = post_json(client, f"/api/reports/{rep_id}/submit", {
            "student_name": "Aluno Assinante",
            "student_cpf": "111.222.333-44"
        }, TestAuth.student_token)
        assert s.status_code == 200

        # 2a. Consulta em SENT -> assinatura do ALUNO presente, EMPRESA ausente
        r_sent = client.get(f"/api/reports/{rep_id}/pdf?view=inline", headers={"Authorization": f"Bearer {TestAuth.student_token}"})
        assert r_sent.status_code == 200
        text_sent = _extract_pdf_text(r_sent.data)
        assert b"ASSINADO DIGITALMENTE" in text_sent
        assert b"Aluno Assinante" in text_sent
        assert b"Supervisor Teste" not in text_sent

        # 3. Empresa aprova -> status COMPANY_APPROVED
        a_comp = post_json(client, f"/api/reports/{rep_id}/approve", {
            "notes": "Aprovado empresa",
            "supervisor_name": "Supervisor Teste",
            "supervisor_cpf": "555.666.777-88"
        }, TestAuth.company_token)
        assert a_comp.status_code == 200

        # 3a. Consulta em COMPANY_APPROVED -> assinaturas do Aluno E da Empresa presentes
        r_comp = client.get(f"/api/reports/{rep_id}/pdf?view=inline", headers={"Authorization": f"Bearer {TestAuth.company_token}"})
        assert r_comp.status_code == 200
        text_comp = _extract_pdf_text(r_comp.data)
        assert b"ASSINADO DIGITALMENTE" in text_comp
        assert b"Aluno Assinante" in text_comp
        assert b"Supervisor Teste" in text_comp

