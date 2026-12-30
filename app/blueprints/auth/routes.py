from flask import Blueprint, flash, redirect, render_template, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError
from ...extensions import db
from ...models import User
from .forms import LoginForm, RegistrationForm

bp = Blueprint("auth", __name__)


@bp.route("/connexion", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.by_email(form.email.data)
        if user and user.verify(form.password.data):
            session.clear()
            login_user(user)
            return redirect(url_for("dashboard.home"))
        flash("Adresse ou mot de passe incorrect, ou compte inactif.", "error")
    return render_template("auth/login.html", form=form)


@bp.route("/inscription", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(nom=form.nom.data, email=form.email.data.strip().lower(), role="apprenant")
        user.set_password(form.password.data)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Cette adresse est déjà utilisée.", "error")
        else:
            session.clear()
            login_user(user)
            return redirect(url_for("dashboard.home"))
    return render_template("auth/login.html", form=form, register=True)


@bp.post("/deconnexion")
@login_required
def logout():
    logout_user()
    session.clear()
    return redirect(url_for("courses.index"))
