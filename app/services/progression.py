from flask import abort
from flask_login import current_user
from sqlalchemy import text
from ..extensions import db
from ..models import Attempt, User


def learner_only():
    if current_user.trainer:
        abort(403)


def progress(uid):
    rows = db.session.execute(text("SELECT * FROM v_progression WHERE user_id=:id ORDER BY module_id"),
                              {"id": uid}).mappings()
    return {row.module_id: row for row in rows}


def accessible(uid, mid):
    row = progress(uid).get(mid)
    if not row or row.etat == "verrouille":
        abort(403)
    return row


def own_attempt(uid, aid, lock=False):
    stmt = db.select(Attempt).where(Attempt.id == aid, Attempt.user_id == uid)
    if lock:
        stmt = stmt.with_for_update()
    attempt = db.session.scalar(stmt)
    if not attempt:
        abort(404)
    accessible(uid, attempt.module_id)
    return attempt


def lock_user(uid):
    db.session.execute(db.select(User.id).where(User.id == uid).with_for_update())
