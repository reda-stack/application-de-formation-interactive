from sqlalchemy import FetchedValue
from ..extensions import db


class Certificate(db.Model):
    __tablename__ = "certificates"
    id = db.Column(db.Integer, db.Identity(always=True), primary_key=True)
    user_id = db.Column(db.ForeignKey("users.id"), nullable=False, unique=True)
    uuid = db.Column(db.Uuid, unique=True, nullable=False, server_default=FetchedValue())
    date_emission = db.Column(db.DateTime(timezone=True), nullable=False, server_default=FetchedValue())
    chemin_pdf = db.Column(db.Text)
    user = db.relationship("User")
