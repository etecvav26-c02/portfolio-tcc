from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from app import login_manager
from app.models import User

main_bp = Blueprint("main", __name__)


@login_manager.user_loader
def load_user(user_id):
    try:
        return User.query.get(user_id)
    except Exception:
        return None


@main_bp.route("/")
def index():
    return render_template("index.html")


@main_bp.route("/login", methods=["GET"])
def login_page():
    return render_template("index.html")


@main_bp.route("/login", methods=["POST"])
def login_post():
    email = request.form.get("email")
    password = request.form.get("password")
    if not email or not password:
        flash("Email e senha são necessários", "danger")
        return redirect(url_for("main.login_page"))

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        flash("Credenciais inválidas", "danger")
        return redirect(url_for("main.login_page"))

    login_user(user)
    return redirect(url_for("main.dashboard"))


@main_bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("main.index"))


@main_bp.route("/dashboard")
def dashboard():
    if not current_user.is_authenticated:
        return redirect(url_for("main.login_page"))
    role = getattr(current_user, "role", None)
    if role == "student":
        return redirect(url_for("main.student"))
    if role == "company":
        return redirect(url_for("main.company"))
    if role == "school":
        return redirect(url_for("main.school"))
    return render_template("index.html")


@main_bp.route("/student")
@login_required
def student():
    return render_template("index.html")


@main_bp.route("/company")
@login_required
def company():
    return render_template("index.html")


@main_bp.route("/school")
@login_required
def school():
    return render_template("index.html")
