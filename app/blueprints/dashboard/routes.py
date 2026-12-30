from flask import Blueprint, render_template, redirect, url_for
from flask_login import current_user, login_required
from ...extensions import db
from ...models import Certificate, Attempt
from ...services.progression import progress, learner_only
from ...services.analytics import modules, stats, group, skill_results

bp = Blueprint("dashboard", __name__)


@bp.get("/tableau-de-bord")
@login_required
def home():
    if current_user.trainer:
        return redirect(url_for("dashboard.trainer"))
    rows = progress(current_user.id)
    required = [r for r in rows.values() if r.obligatoire]
    passed = sum(r.etat == "valide" for r in required)
    cert = db.session.scalar(db.select(Certificate).filter_by(user_id=current_user.id))
    return render_template("dashboard/learner.html", progress=rows, modules=modules(),
                           passed=passed, total=len(required), cert=cert)


@bp.get("/historique")
@login_required
def history():
    learner_only()
    attempts = db.session.scalars(db.select(Attempt).filter_by(user_id=current_user.id)
                                  .order_by(Attempt.debut.desc())).all()
    return render_template("quiz/history.html", attempts=attempts)


@bp.get("/formateur")
@login_required
def trainer():
    if not current_user.trainer:
        return redirect(url_for("dashboard.home"))
    return render_template("dashboard/trainer.html", stats=stats(), people=group(), skills=skill_results())
