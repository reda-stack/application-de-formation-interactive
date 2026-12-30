import os
import pytest
from app import create_app
from app.extensions import db
from app.models import User


@pytest.fixture(scope="session")
def app(tmp_path_factory):
    if not os.environ.get("TEST_DATABASE_URL"):
        pytest.skip("Lancer tests/run_isolated.py pour créer une base éphémère.")
    app = create_app({"TESTING":True,"WTF_CSRF_ENABLED":False,"SECRET_KEY":"test"})
    app.instance_path = str(tmp_path_factory.mktemp("instance"))
    os.makedirs(app.instance_path + "/certificates",exist_ok=True)
    yield app
    with app.app_context():
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


def signup(client, number):
    from uuid import uuid4
    email = f"test{number}-{uuid4().hex}@example.invalid"
    response = client.post("/inscription", data=dict(nom="Camille Test",email=email,
            password="MotTest-0000",confirm="MotTest-0000"),follow_redirects=True)
    assert response.status_code == 200 and b"Camille Test" in response.data
    with client.session_transaction() as session:
        return int(session["_user_id"]), email
