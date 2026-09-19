"""
backend/seed.py — Popula o banco de dados com dados de demonstração e teste.
"""
from datetime import date, timedelta
from app import create_app, db
from app.models import (
    User, Company, Institution, SchoolResponsible,
    Internship, Report, DailyEntry, InternshipStatus, ReportStatus
)

def seed_database():
    app = create_app()
    with app.app_context():
        db.create_all()

        if User.query.filter_by(email="admin@estagify.com").first():
            print("Banco já populado. Pulando seed.")
            return

        print("Populando banco de dados...")

        # 1. Usuários
        admin = User(
            name="Administrador do Sistema",
            identifier="00000000000",
            email="admin@estagify.com",
            role="admin"
        )
        admin.set_password("admin123")

        student = User(
            name="João Silva",
            identifier="123456",
            email="joao.silva@aluno.cps.sp.gov.br",
            role="student",
            phone="(11) 99999-8888"
        )
        student.set_password("senha123")

        company_user = User(
            name="Carlos Pereira",
            identifier="12345678000190",
            email="carlos.pereira@techcorp.com",
            role="company",
            phone="(11) 98888-7777"
        )
        company_user.set_password("senha123")

        school_user = User(
            name="Ana Lima",
            identifier="654321",
            email="ana.lima@etec.sp.gov.br",
            role="school",
            phone="(11) 97777-6666"
        )
        school_user.set_password("senha123")

        db.session.add_all([admin, student, company_user, school_user])
        db.session.flush()

        # 2. Instituição e Escola
        institution = Institution(
            name="ETEC Vasco Antônio Venchiarutti",
            cnpj="62.823.257/0001-09",
            address="Av. Engenheiro Tasso Pinheiro, 700 - Terra Nova, Jundiaí - SP",
            email="secretaria@etecvav.sp.gov.br"
        )
        db.session.add(institution)
        db.session.flush()

        school_resp = SchoolResponsible(
            name="Ana Lima",
            identifier="654321",
            position="Coordenadora de Estágios",
            email="ana.lima@etec.sp.gov.br",
            user_id=school_user.id,
            institution_id=institution.id
        )
        db.session.add(school_resp)

        # 3. Empresa
        company = Company(
            corporate_name="TechCorp Sistemas Ltda.",
            trade_name="TechCorp",
            cnpj="12.345.678/0001-90",
            city="Jundiaí",
            state="SP",
            email="contato@techcorp.com",
            responsible_user_id=company_user.id
        )
        db.session.add(company)
        db.session.flush()

        # 4. Estágio
        internship = Internship(
            student_id=student.id,
            company_id=company.id,
            institution_id=institution.id,
            start_date=date(2026, 2, 1),
            end_date=date(2026, 7, 31),
            weekly_hours=20,
            total_hours=400,
            sector="Desenvolvimento de Software",
            supervisor_name="Carlos Pereira",
            supervisor_role="Gerente de Engenharia",
            status=InternshipStatus.ACTIVE
        )
        db.session.add(internship)
        db.session.flush()

        # 5. Relatórios de exemplo
        # Relatório 1: Aprovado pela empresa e escola (assinado)
        rep1 = Report(
            internship_id=internship.id,
            student_id=student.id,
            report_type="partial",
            status=ReportStatus.SIGNED,
            period_start=date(2026, 2, 1),
            period_end=date(2026, 2, 28),
            activities_summary="Integração ao ambiente de desenvolvimento, configuração de repositórios e primeiros módulos em Python.",
            company_approved_by=company_user.id,
            school_approved_by=school_user.id
        )
        db.session.add(rep1)

        # Relatório 2: Aprovado pela empresa, aguardando escola
        rep2 = Report(
            internship_id=internship.id,
            student_id=student.id,
            report_type="partial",
            status=ReportStatus.COMPANY_APPROVED,
            period_start=date(2026, 3, 1),
            period_end=date(2026, 3, 31),
            activities_summary="Desenvolvimento de rotas de API e modelagem de dados.",
            pending_with="school",
            company_approved_by=company_user.id,
            company_notes="Excelente desempenho no período."
        )
        db.session.add(rep2)

        # Relatório 3: Enviado pelo aluno, aguardando empresa
        rep3 = Report(
            internship_id=internship.id,
            student_id=student.id,
            report_type="partial",
            status=ReportStatus.SENT,
            period_start=date(2026, 4, 1),
            period_end=date(2026, 4, 30),
            activities_summary="Refatoração de código, testes unitários e documentação técnica.",
            pending_with="company"
        )
        db.session.add(rep3)

        db.session.commit()
        print("Banco de dados populado com sucesso!")

if __name__ == "__main__":
    seed_database()
