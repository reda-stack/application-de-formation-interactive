from ..extensions import db


class Question(db.Model):
    __tablename__ = "questions"
    id = db.Column(db.Integer, db.Identity(always=True), primary_key=True)
    skill_id = db.Column(db.ForeignKey("skills.id"), nullable=False)
    enonce = db.Column(db.Text, nullable=False)
    poids = db.Column(db.Numeric(8, 2), nullable=False)
    explication = db.Column(db.Text, nullable=False)
    version = db.Column(db.Integer, nullable=False, default=1)
    active = db.Column(db.Boolean, nullable=False, default=True)
    choices = db.relationship("Choice", order_by="Choice.id")


class Choice(db.Model):
    __tablename__ = "choices"
    id = db.Column(db.Integer, db.Identity(always=True), primary_key=True)
    question_id = db.Column(db.ForeignKey("questions.id"), nullable=False)
    texte = db.Column(db.Text, nullable=False)
    correct = db.Column(db.Boolean, nullable=False, default=False)
