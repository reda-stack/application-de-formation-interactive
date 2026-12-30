from sqlalchemy import text
from sqlalchemy.orm import selectinload
from ..extensions import db
from ..models import Module


def modules():
    stmt = db.select(Module).options(
        selectinload(Module.skills), selectinload(Module.prerequisites)
    ).order_by(Module.id)
    return db.session.scalars(stmt).all()


def stats():
    return db.session.execute(text("""
        SELECT code, titre, count(*) AS effectif,
               count(*) FILTER (WHERE etat='valide') AS valides,
               count(meilleure_note) AS notes, round(avg(meilleure_note), 1) AS moyenne
        FROM v_progression GROUP BY module_id, code, titre ORDER BY module_id
    """)).mappings().all()


def group():
    return db.session.execute(text("""
        SELECT p.user_id, p.nom, count(*) FILTER (WHERE p.etat='valide' AND p.obligatoire) AS acquis,
               count(*) FILTER (WHERE p.obligatoire) AS requis, sum(p.nb_essais) AS essais, c.uuid
        FROM v_progression p LEFT JOIN certificates c ON c.user_id=p.user_id
        GROUP BY p.user_id,p.nom,c.uuid ORDER BY p.nom,p.user_id
    """)).mappings().all()


def skill_results():
    return db.session.execute(text("""
        SELECT skill_id, libelle, round(avg(note),1) AS note
        FROM v_resultats_competences
        GROUP BY skill_id,libelle ORDER BY avg(note),skill_id
    """)).mappings().all()
