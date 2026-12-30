from sqlalchemy import text
from ..extensions import db


def feedback(aid):
    return db.session.execute(text("""
        SELECT libelle, points, total, note, retour FROM v_resultats_competences
        WHERE attempt_id=:id ORDER BY skill_id
    """), {"id": aid}).mappings().all()
