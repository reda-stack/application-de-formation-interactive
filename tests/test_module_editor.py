"""Éditeur des modules sur PostgreSQL éphémère. Chaque scénario annule ses données."""
from uuid import uuid4
import re

import pytest
from sqlalchemy import text
from app.extensions import db
from app.models import Attempt, Certificate, Module, User
from conftest import signup


@pytest.fixture
def author(app):
    with app.app_context():
        engine = db.engines[None]
        connection = engine.connect()
        transaction = connection.begin()
        connection.begin_nested()
        db.engines[None] = connection
    try:
        password = uuid4().hex
        email = f"{uuid4().hex}@example.invalid"
        with app.app_context():
            account = User(nom="Formatrice", email=email, role="formateur")
            account.set_password(password)
            db.session.add(account)
            db.session.commit()
        editor = app.test_client()
        assert editor.post("/connexion", data=dict(email=email, password=password)).status_code == 302
        yield editor
    finally:
        with app.app_context():
            db.session.remove()
            db.engines[None] = engine
            transaction.rollback()
            connection.close()


def new_course(**overrides):
    data = dict(titre="Dictionnaires", contenu="Clés et valeurs\nDeuxième ligne",
                sous_titre="Lire une clé", exemple="if data:\n    print(data)",
                exercice="Récupérez le prix.", solution="print(data['prix'])", solution_code="y",
                seuil=75, max_tentatives=2, competences="Clés", questions_par_competence=1)
    return dict(data, **overrides)


def revision_of(response):
    return re.search(r'name="revision"[^>]*value="([^"]+)"', response.text)[1]


def test_teacher_only(app, client):
    assert client.get("/admin/modules/nouveau").status_code == 302
    signup(client, 74)
    for path in ("/admin/modules/nouveau","/admin/modules/1/contenu"):
        assert client.get(path).status_code == 403
        assert client.post(path, data=new_course()).status_code == 403


def test_creation_and_quiz_activation(author, client, app):
    new = author.get("/admin/modules/nouveau")
    assert new.status_code == 200 and "Aperçu apprenant" in new.text
    assert author.post("/admin/modules/nouveau", data=new_course()).status_code == 302
    with app.app_context():
        course = db.session.scalar(db.select(Module).filter_by(code="M4"))
        assert not course.obligatoire and not course.quiz_ready
        assert course.lesson.exemple == "if data:\n    print(data)"
        assert course.lesson.solution_code and course.max_tentatives == 2
        mid, sid = course.id, course.skills[0].id
    preview = client.get("/").text
    assert "Dictionnaires" in preview and "pyforma_lesson" not in preview
    assert "Récupérez le prix." in preview and "print(data" not in preview
    uid, _ = signup(client, 75)
    detail = client.get(f"/modules/{mid}")
    assert "Clés et valeurs" in detail.text and "en préparation" in detail.text
    assert "Commencer le quiz" not in detail.text
    assert client.post(f"/modules/{mid}/tentatives").status_code == 302
    with app.app_context():
        assert db.session.scalar(db.select(Attempt).filter_by(user_id=uid)) is None
    assert author.post("/admin/modules/1", data=dict(seuil=70,max_tentatives=3,
                        change_prerequisites=1, prerequis=mid)).status_code == 400
    question = dict(skill_id=sid, enonce="Quelle valeur ?", poids=1, option1="10",
                    option2="20", option3="30", solution=2, explication="La clé vaut 20.")
    assert author.post("/admin/questions/nouvelle", data=question).status_code == 302
    assert "Commencer le quiz" in client.get(f"/modules/{mid}").text
    quiz = client.post(f"/modules/{mid}/tentatives", follow_redirects=True)
    assert quiz.status_code == 200 and "Quelle valeur" in quiz.text
    with app.app_context():
        a = db.session.scalar(db.select(Attempt).filter_by(user_id=uid))
        item = a.items[0]
        aid = a.id
        answer = {f"answer_{item.id}": next(c.id for c in item.question.choices if c.correct)}
    result = client.post(f"/tentatives/{aid}/soumettre", data=answer, follow_redirects=True)
    assert "Module validé" in result.text
    with app.app_context():
        assert not db.session.scalar(db.select(Certificate).filter_by(user_id=uid))
        assert db.session.scalar(text("SELECT admissible_certificat(1)"))


def test_existing_lesson_and_concurrent_edit(author, client, app):
    uid, _ = signup(client, 76)
    quiz = client.post("/modules/1/tentatives", follow_redirects=True)
    assert "Essai 1" in quiz.text
    path = "/admin/modules/1/contenu"
    page = author.get(path)
    assert "Types et opérations" in page.text and "Prédisez le résultat" in page.text
    payload = new_course(titre="Bases de Python", contenu="Un texte <script>exemple</script>",
                         revision=revision_of(page))
    assert author.post(path, data=payload).status_code == 302
    assert author.post(path, data=dict(payload, contenu="Autre copie")).status_code == 409
    detail = client.get("/modules/1")
    assert "&lt;script&gt;exemple&lt;/script&gt;" in detail.text
    assert "Autre copie" not in detail.text and "Reprendre le quiz" in detail.text
    with app.app_context():
        m = db.session.get(Module, 1)
        assert m.seuil == 70 and m.obligatoire and len(m.skills)==2
        assert db.session.scalar(db.select(Attempt).filter_by(user_id=uid)).fin is None


def test_rules_and_validation(author, client, app):
    path = "/admin/modules/nouveau"
    for changes in (dict(titre="   "), dict(contenu="\t"), dict(titre="bases de python"),
                    dict(competences="Boucles\nboucles"), dict(prerequis=999999),
                    dict(exercice="",solution="Réponse"),dict(seuil=105),dict(max_tentatives=0)):
        result = author.post(path, data=new_course(**changes))
        assert result.status_code == 200 and 'class="field-error"' in result.text
    assert author.post(path, data=new_course(prerequis=1,competences="")).status_code == 302
    with app.app_context():
        course = db.session.scalar(db.select(Module).filter_by(code="M4"))
        assert course.skills[0].libelle == course.titre
        assert [p.id for p in course.prerequisites] == [1]
        mid = course.id
    signup(client,77)
    assert client.get(f"/modules/{mid}").status_code == 403
    assert author.get("/admin/modules/444444/contenu").status_code == 404
