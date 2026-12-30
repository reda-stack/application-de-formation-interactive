from app.extensions import db
from app.models import Attempt, Question, User, Choice
from conftest import signup


def trainer(client, app):
    with app.app_context():
        u = User.by_email("admin.defi@example.invalid")
        if not u:
            u = User(nom="Test Formateur", email="admin.defi@example.invalid", role="formateur")
            u.set_password("Exemple-secret!")
            db.session.add(u)
            db.session.commit()
    client.post("/connexion", data=dict(email="admin.defi@example.invalid", password="Exemple-secret!"))


def test_teacher_access(client,app):
    uid,_=signup(client,10)
    assert client.get("/admin/apprenants/1").status_code == 403
    assert client.post("/admin/questions/nouvelle").status_code == 403
    other=app.test_client()
    trainer(other,app)
    assert "Graine" in other.get("/admin/apprenants/1").text
    assert other.post("/admin/apprenants/1/statut",data={"actif":1}).status_code == 403
    assert other.post(f"/admin/apprenants/{uid}/statut",data={"actif":0}).status_code == 302
    assert client.get("/historique").status_code == 302
    assert other.post(f"/admin/apprenants/{uid}/statut",data={"actif":1}).status_code == 302


def test_dependency_cycle(client, app):
    trainer(client, app)
    r=client.post("/admin/modules/1", data=dict(seuil=80,max_tentatives=3,change_prerequisites=1,prerequis=3),follow_redirects=True)
    assert "boucle" in r.text


def test_question_versions(client, app):
    trainer(client, app)
    with app.app_context():
        attempt = db.session.get(Attempt, 1)
        q=attempt.items[0].question
        original=q.enonce
        qid=q.id
    assert client.get("/admin/questions/nouvelle").status_code == 200
    assert client.get(f"/admin/questions/{qid}").status_code == 200
    data=dict(enonce="Nouvelle version du quiz", explication="Une explication", poids="2.50",
              option1="1", option2="2", option3="3", solution="2")
    assert client.post(f"/admin/questions/{qid}",data=data).status_code == 302
    with app.app_context():
        old=db.session.get(Question, qid)
        new=db.session.scalar(db.select(Question).filter_by(enonce=data["enonce"]))
        assert old.enonce==original and not old.active
        assert new.active and new.version==2 and new.choices[1].correct
        assert db.session.scalar(db.select(db.func.count(Question.id)).where(Question.active)) == 30


def test_demo(app):
    runner=app.test_cli_runner()
    result=runner.invoke(args=["activer-demo","--numero","9","--password","Testlocal-321!"])
    assert result.exit_code==0, result.output
    test=app.test_client()
    test.post("/connexion",data=dict(email="a09@example.invalid",password="Testlocal-321!"))
    assert "Reprendre le quiz" in test.get("/tableau-de-bord").text
    response=test.post("/modules/2/tentatives",follow_redirects=True)
    assert "Essai 3" in response.text and response.text.count(" checked")==2
    assert runner.invoke(args=["activer-demo","--numero","9","--password","AutreMotTest!"]).exit_code!=0
