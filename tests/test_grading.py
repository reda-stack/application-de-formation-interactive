from app.extensions import db
from sqlalchemy import text

def test_grading(app):
    with app.app_context():
        assert db.session.scalar(text("""
          SELECT count(*) FROM attempts a JOIN (
            SELECT attempt_id, 100*sum(obtenus)/sum(possibles) AS note
            FROM v_points GROUP BY attempt_id
          ) t ON t.attempt_id=a.id WHERE a.fin IS NOT NULL AND
            (a.score<>t.note OR (a.statut='reussie')<>(t.note>=a.seuil_applique))"""))==0
