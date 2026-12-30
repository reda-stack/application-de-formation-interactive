from conftest import signup
from app.extensions import db
from app.models import Attempt, Certificate

def test_lock_and_limit(client, app):
    uid, _ = signup(client,1)
    assert client.get("/modules/2").status_code==403
    assert client.post("/modules/2/tentatives").status_code==403
    assert client.get("/admin/questions").status_code==403
    for n in (1,2,3):
        path = client.post("/modules/1/tentatives").location
        assert path and client.get(path).status_code == 200
        assert client.post(path+"/soumettre",data={"confirm_missing":"yes"}).status_code==302
    assert client.post("/modules/1/tentatives").status_code==403
    with app.app_context():
        assert len(db.session.scalars(db.select(Attempt).filter_by(user_id=uid,statut="echouee")).all())==3
        assert db.session.scalar(db.select(Certificate).filter_by(user_id=uid)) is None
