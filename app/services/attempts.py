from secrets import randbits
from flask import abort
from sqlalchemy.dialects.postgresql import insert
from ..extensions import db
from ..models import Answer, Attempt, AttemptQuestion, Question
from .draw import draw
from .progression import accessible, lock_user


def start_or_resume(uid, module):
    lock_user(uid)
    row = accessible(uid, module.id)
    if row.essai_ouvert:
        return row.essai_ouvert
    if row.etat != "disponible":
        abort(403)
    groups = [[q.id for q in skill.questions if q.active and len(q.choices) >= 2
               and sum(c.correct for c in q.choices) == 1] for skill in module.skills]
    seed = randbits(63)
    ids = draw(groups, module.questions_par_competence, seed)
    attempt = Attempt(user_id=uid, module_id=module.id, graine=seed)
    db.session.add(attempt)
    db.session.flush()
    aid = attempt.id
    db.session.add_all(AttemptQuestion(attempt_id=aid, question_id=qid, position=pos)
                       for pos, qid in enumerate(ids, 1))
    db.session.commit()
    return aid


def save(attempt, item_id, choice_id):
    if attempt.fin:
        abort(409)
    item = next((i for i in attempt.items if i.id == item_id), None)
    if not item or not any(c.id == choice_id for c in item.question.choices):
        abort(400)
    query = insert(Answer).values(attempt_question_id=item.id, choice_id=choice_id)
    db.session.execute(query.on_conflict_do_update(index_elements=[Answer.attempt_question_id],
                                                  set_={"choice_id": choice_id}))


def finish(attempt, fields):
    if attempt.fin:
        return
    for item in attempt.items:
        key = f"answer_{item.id}"
        if key in fields:
            save(attempt, item.id, fields.get(key, type=int))
        elif not fields.get("confirm_missing"):
            abort(400)
    # Le déclencheur cycle_tentative calcule score et statut, puis apres_validation crée l'UUID.
    attempt.fin = db.func.clock_timestamp()
    db.session.commit()
