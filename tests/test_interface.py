"""Contrôles du HTML réellement rendu par Flask, sans navigateur externe."""
from html.parser import HTMLParser
from uuid import uuid4

from conftest import signup
from app.extensions import db
from app.models import User


class Page(HTMLParser):
    def __init__(self, response):
        super().__init__()
        self.elements = []
        self.feed(response.text)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))

    def tags(self, tag):
        return [attrs for name, attrs in self.elements if name == tag]

    def check_structure(self):
        assert len(self.tags("h1")) == 1
        assert self.tags("main")[0]["id"] == "principal"
        assert any(link.get("href") == "#principal" for link in self.tags("a"))
        ids = [attrs["id"] for _, attrs in self.elements if "id" in attrs]
        assert len(ids) == len(set(ids))
        assert any("width=device-width" in meta.get("content", "") for meta in self.tags("meta"))
        assert all({"alt", "width", "height"} <= img.keys() for img in self.tags("img"))
        assert all(svg.get("aria-hidden") == "true" for svg in self.tags("svg"))
        assert all("name" in field for field in self.tags("input"))


def test_public_pages_and_local_assets(client):
    resources = set()
    for path in ["/", "/inscription", "/connexion", "/introuvable"]:
        response = client.get(path)
        assert response.status_code == (404 if path == "/introuvable" else 200)
        page = Page(response)
        page.check_structure()
        for tag in ("img", "script", "link"):
            for attrs in page.tags(tag):
                resources.add(attrs.get("src") or attrs["href"])
    assert "/static/img/atelier-python.png" in resources
    for url in resources:
        assert url.startswith("/static/")
        with client.get(url) as asset:
            assert asset.status_code == 200
            assert asset.content_length > 0


def test_navigation_and_quiz_form(client):
    signup(client, 55)
    for path in ["/tableau-de-bord", "/historique", "/modules", "/modules/1"]:
        page = Page(client.get(path))
        page.check_structure()
        assert all(not a.get("href", "").startswith("/admin") for a in page.tags("a"))
        assert not any(a.get("href") == "/modules/2" for a in page.tags("a"))
    page = Page(client.post("/modules/1/tentatives", follow_redirects=True))
    page.check_structure()
    questions = page.tags("fieldset")
    assert len(questions) == 6
    for q in questions:
        assert q["data-save"].startswith("/tentatives/")
        assert any(a["href"] == "#" + q["id"] for a in page.tags("a"))
    assert len({i["name"] for i in page.tags("input") if i.get("type") == "radio"}) == 6
    assert any(i["name"] == "confirm_missing" for i in page.tags("input"))


def test_trainer_navigation_and_editing(client, app):
    with app.app_context():
        user = User(nom="Formatrice Test", email=f"{uuid4().hex}@example.invalid", role="formateur")
        password = uuid4().hex
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        login = dict(email=user.email, password=password)
    client.post("/connexion", data=login)
    for path in ["/formateur", "/admin/apprenants", "/admin/apprenants/1", "/admin/modules",
                 "/admin/questions", "/admin/questions/nouvelle"]:
        response = client.get(path)
        assert response.status_code == 200
        page = Page(response)
        page.check_structure()
        if path in ("/formateur", "/admin/apprenants", "/admin/questions"):
            assert any(i.get("type") == "search" and "aria-label" in i for i in page.tags("input"))
        if path.endswith("/nouvelle"):
            choices = [i for i in page.tags("input") if i["name"] == "solution"]
            assert {i["value"] for i in choices} == {"1", "2", "3"}
            assert all(i["type"] == "radio" and i["aria-label"] for i in choices)
