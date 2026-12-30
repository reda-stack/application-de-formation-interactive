from conftest import signup
from app.extensions import db
from app.models import Attempt, Certificate

def test_full_path(client,app):
    uid,_=signup(client,3)
    for mid in [1,2,3]:
        path=client.post(f"/modules/{mid}/tentatives").location
        with app.app_context():
            a=db.session.scalar(db.select(Attempt).filter_by(user_id=uid,module_id=mid))
            data={f"answer_{i.id}":next(c.id for c in i.question.choices if c.correct) for i in a.items}
        assert len(data)==6
        r=client.post(path+"/soumettre",data=data,follow_redirects=True)
        assert "Module validé" in r.text
        assert client.post(path+"/soumettre",data=data).status_code==302
        with app.app_context():
            cert=db.session.scalar(db.select(Certificate).filter_by(user_id=uid))
            assert (cert is not None)==(mid==3)
            if cert:
                url=f"/certificats/{cert.uuid}.pdf"
    assert "Certificat PDF" in client.get("/tableau-de-bord").text
    with client.get(url) as pdf:
        assert pdf.data.startswith(b"%PDF")
        with client.get(url) as copy:
            assert copy.data==pdf.data
    client.post("/deconnexion")
    signup(client,4)
    assert client.get(url).status_code==403
    assert client.get(path).status_code==404
    assert client.get(f"/apprenants/{uid}/bilan.csv").status_code==403
