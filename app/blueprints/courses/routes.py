from flask import Blueprint, render_template, redirect, url_for
from flask_login import current_user, login_required
from ...extensions import db
from ...models import Module, Question
from ...services.analytics import modules
from ...services.progression import accessible, learner_only, progress

bp = Blueprint("courses", __name__)


@bp.get("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))
    return render_template("index.html", modules=modules(),
        count=db.session.scalar(db.select(db.func.count(Question.id)).filter_by(active=True)))


@bp.get("/modules")
@login_required
def listing():
    learner_only()
    return render_template("courses/list.html", modules=modules(), progress=progress(current_user.id))


@bp.get("/modules/<int:mid>")
@login_required
def detail(mid):
    learner_only()
    module = db.get_or_404(Module, mid)
    row = accessible(current_user.id, mid)
    return render_template("courses/detail.html", m=module, row=row, lesson=module.lesson)
