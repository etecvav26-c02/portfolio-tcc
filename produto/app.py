import os
from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_admin import Admin
from flask_admin.contrib.sqla import ModelView

app = Flask(__name__)

app.config["SECRET_KEY"] = "estagify-dev-secret"
app.config["SQLALCHEMY_DATABASE_URI"] = "postgresql://postgres:@localhost:5432/estagify_db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# É só criar o banco de dados com o comando "createdb estagify_db"
# Depois rodar o app.py com o comando "python app.py"


# ── Models ───
class User(db.Model):
    __tablename__ = "users"
    id    = db.Column(db.Integer, primary_key=True)
    name  = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(200), unique=True, nullable=False)
    role  = db.Column(db.String(20), nullable=False, default="student")

    def __repr__(self):
        return f"<User {self.name}>"


class Company(db.Model):
    __tablename__ = "companies"
    id             = db.Column(db.Integer, primary_key=True)
    corporate_name = db.Column(db.String(300), nullable=False)
    cnpj           = db.Column(db.String(18), unique=True, nullable=False)

    def __repr__(self):
        return f"<Company {self.corporate_name}>"


class Institution(db.Model):
    __tablename__ = "institutions"
    id   = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(300), nullable=False)
    cnpj = db.Column(db.String(18), unique=True, nullable=False)

    def __repr__(self):
        return f"<Institution {self.name}>"


class Internship(db.Model):
    __tablename__ = "internships"
    id             = db.Column(db.Integer, primary_key=True)
    student_id     = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    company_id     = db.Column(db.Integer, db.ForeignKey("companies.id"), nullable=False)
    institution_id = db.Column(db.Integer, db.ForeignKey("institutions.id"), nullable=False)
    start_date     = db.Column(db.Date, nullable=False)
    end_date       = db.Column(db.Date, nullable=False)
    status         = db.Column(db.String(30), default="pending")

    student     = db.relationship("User",        foreign_keys=[student_id])
    company     = db.relationship("Company",     foreign_keys=[company_id])
    institution = db.relationship("Institution", foreign_keys=[institution_id])

    def __repr__(self):
        return f"<Internship {self.id} [{self.status}]>"


# ── Flask-Admin ──
admin = Admin(app, name="Estagify Admin", template_mode="bootstrap3")
admin.add_view(ModelView(User,        db.session, name="Usuários"))
admin.add_view(ModelView(Company,     db.session, name="Empresas"))
admin.add_view(ModelView(Institution, db.session, name="Instituições"))
admin.add_view(ModelView(Internship,  db.session, name="Estágios"))


# ── Rotas ──
@app.route('/')
def index():
    """Página principal — renderiza o template da demo."""
    return render_template('index.html')


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)