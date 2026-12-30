from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from ...extensions import db
from ...models import Module
from ...services.attempts import start_or_resume, save, finish
from ...services.grading import feedback
from ...services.progression import learner_only, own_attempt, lock_user

bp = Blueprint("quiz", __name__)


@bp.before_request
@login_required
def check_access():
    learner_only()


@bp.post("/modules/<int:mid>/tentatives")
def start(mid):
    module = db.get_or_404(Module, mid)
    try:
        aid = start_or_resume(current_user.id, module)
    except ValueError as err:
        db.session.rollback()
        flash(str(err), "error")
        return redirect(url_for("courses.detail", mid=mid))
    return redirect(url_for("quiz.show", aid=aid))


@bp.get("/tentatives/<int:aid>")
def show(aid):
    attempt = own_attempt(current_user.id, aid)
    if attempt.fin:
        return render_template("quiz/result.html", a=attempt, skills=feedback(aid))
    return render_template("quiz/attempt.html", a=attempt)


@bp.put("/tentatives/<int:aid>/reponses/<int:item>")
def answer(aid, item):
    attempt = own_attempt(current_user.id, aid, lock=True)
    payload = request.get_json()
    if not isinstance(payload, dict) or type(payload.get("choice_id")) is not int:
        abort(400)
    save(attempt, item, payload["choice_id"])
    db.session.commit()
    return {"ok": True}


@bp.post("/tentatives/<int:aid>/soumettre")
def submit(aid):
    lock_user(current_user.id)
    attempt = own_attempt(current_user.id, aid, lock=True)
    finish(attempt, request.form)
    return redirect(url_for("quiz.show", aid=aid))
