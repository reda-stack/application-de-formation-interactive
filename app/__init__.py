import os
from pathlib import Path

from flask import Flask, render_template
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError
from .config import Config
from .extensions import csrf, db, login, migrate


def create_app(overrides=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    app.config.update(overrides or {})
    if app.testing:
        test_url = (overrides or {}).get("SQLALCHEMY_DATABASE_URI") or os.getenv("TEST_DATABASE_URL")
        if not test_url or make_url(test_url).database != "formation_test":
            raise RuntimeError("Tests autorisés uniquement sur formation_test.")
        app.config["SQLALCHEMY_DATABASE_URI"] = test_url
    if not app.secret_key or not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError("Configurer SECRET_KEY et DATABASE_URL dans .env.")
    Path(app.instance_path, "certificates").mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    login.init_app(app)
    csrf.init_app(app)
    migrate.init_app(app, db)
    login.login_view = "auth.login"
    login.login_message = "Connectez-vous pour continuer."

    from .models import User
    from .blueprints import admin, auth, courses, dashboard, exports, quiz
    from .cli import register
    for module in (auth, courses, quiz, dashboard, admin, exports):
        app.register_blueprint(module.bp)
    register(app)

    @login.user_loader
    def load_user(user_id):
        user = db.session.get(User, int(user_id))
        return user if user and user.actif else None

    @app.context_processor
    def labels():
        return {"states": {"valide": "Validé", "en_cours": "En cours", "disponible": "Disponible",
                "verrouille": "Verrouillé", "epuise": "Essais épuisés", "reussie": "Réussie", "echouee": "Échouée"}}

    @app.errorhandler(OperationalError)
    def offline(error):
        db.session.rollback()
        return "Base de données indisponible. Vérifiez le service PostgreSQL et la configuration.", 503

    def show_error(error):
        db.session.rollback()
        return render_template(f"errors/{error.code}.html"), error.code

    for code in (400, 403, 404, 409, 500):
        app.register_error_handler(code, show_error)

    @app.after_request
    def headers(response):
        if response.mimetype != "text/css" and not response.headers.get("Cache-Control"):
            response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        return response

    return app
