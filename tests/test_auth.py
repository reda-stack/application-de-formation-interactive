import re
from app import create_app
from flask import url_for
import pytest

def test_csrf(app):
    app.config['WTF_CSRF_ENABLED']=True
    try:
        with app.test_client() as c:
            form=c.get('/inscription')
            assert form.status_code==200
            token=re.search(r'name="csrf_token"[^>]*value="([^"]+)"',form.text)[1]
            assert c.post('/inscription',data={}).status_code==400
            values=dict(nom='Test Csrf',email='csrf@example.invalid',password='Motdepassetest',confirm='Motdepassetest',csrf_token=token)
            assert c.post('/inscription',data=values).status_code==302
    finally:
        app.config['WTF_CSRF_ENABLED']=False

def test_no_live_database():
    with pytest.raises(RuntimeError):
        create_app(dict(TESTING=True, SQLALCHEMY_DATABASE_URI="postgresql+psycopg://localhost/formation_db"))
