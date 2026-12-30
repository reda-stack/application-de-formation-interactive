from app.extensions import db
from app.services.analytics import modules
from sqlalchemy import text

def test_seed(app):
    with app.app_context():
        assert len(modules())==3
        assert db.session.scalar(text('select count(*) from questions where active'))==30
        assert db.session.scalar(text("select count(*) from users where email ~ '^a(0[1-9]|10)@example[.]invalid$'"))==10
        assert db.session.scalar(text("select count(*) from v_bilan where nom='Apprenant A01'"))==6
