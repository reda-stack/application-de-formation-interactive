from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from ..extensions import db


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, db.Identity(always=True), primary_key=True)
    nom = db.Column(db.Text, nullable=False)
    email = db.Column(db.Text, nullable=False)
    mot_de_passe_hache = db.Column(db.Text)
    role = db.Column(db.Text, nullable=False, default="apprenant")
    actif = db.Column(db.Boolean, nullable=False, default=True)

    @property
    def is_active(self):
        return self.actif

    @property
    def trainer(self):
        return self.role == "formateur"

    def set_password(self, password):
        self.mot_de_passe_hache = generate_password_hash(password)

    def verify(self, password):
        return self.actif and bool(self.mot_de_passe_hache) and check_password_hash(self.mot_de_passe_hache, password)

    @classmethod
    def by_email(cls, email):
        return db.session.scalar(db.select(cls).filter(db.func.lower(cls.email) == email.strip().lower()))
