import csv
from io import StringIO
from sqlalchemy import text
from ..extensions import db


def safe_cell(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "-", "+", "@")):
        return "'" + value
    return value


def make_csv(uid):
    rows = db.session.execute(text("""
        SELECT nom, code, titre, etat, numero, statut, note, seuil_applique, debut, fin,
               competence, note_competence, retour
          FROM v_bilan JOIN modules m USING (code, titre)
         WHERE user_id=:uid ORDER BY m.id, numero, competence
    """), {"uid": uid})
    buf = StringIO(newline="")
    out = csv.writer(buf, delimiter=";")
    out.writerow(rows.keys())
    out.writerows([safe_cell(value) for value in row] for row in rows)
    return buf.getvalue().encode("utf-8-sig")
