from conftest import signup
from app.extensions import db
from app.models import User

def test_csv(client):
    uid,_=signup(client,5)
    csv=client.get(f"/apprenants/{uid}/bilan.csv")
    assert csv.status_code==200 and csv.mimetype=="text/csv"
    assert "M3" in csv.text and "verrouille" in csv.text

def test_trainer(client,app):
    with app.app_context():
        u=User(nom="Prof Test",role="formateur",email="prof@example.invalid")
        u.set_password("TestCompte-1234")
        db.session.add(u)
        db.session.commit()
    client.post("/connexion",data={"email":"prof@example.invalid","password":"TestCompte-1234"})
    for page in ["/formateur","/admin/questions","/admin/apprenants","/admin/modules","/apprenants/1/bilan.csv"]:
        assert client.get(page).status_code==200
    assert client.post("/admin/modules/2",data={"max_tentatives":3,"seuil":70}).status_code==302
    assert client.post("/modules/1/tentatives").status_code==403
