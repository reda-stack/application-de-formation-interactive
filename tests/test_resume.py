from conftest import signup
from app.extensions import db
from app.models import Attempt

def test_resume(client,app):
    uid, email=signup(client,2)
    path=client.post("/modules/1/tentatives").location
    assert client.get("/modules/1").status_code==200
    with app.app_context():
        a=db.session.scalar(db.select(Attempt).filter_by(user_id=uid))
        first=a.items[0]
        item,choice=first.id,first.question.choices[0].id
        wrong=a.items[1].question.choices[0].id
    url=path+f"/reponses/{item}"
    assert client.put(url,json={"choice_id":wrong}).status_code==400
    assert client.put(url,json={"choice_id":choice}).status_code==200
    client.post("/deconnexion")
    assert client.get(path).status_code==302
    client.post("/connexion", data=dict(email=email,password="MotTest-0000"))
    assert path==client.post("/modules/1/tentatives").location
    assert f'value="{choice}" checked' in client.get(path).text
    assert client.get("/historique").status_code==200
    assert app.test_client().get(path).status_code==302
