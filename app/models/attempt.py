from sqlalchemy import FetchedValue
from ..extensions import db


class Attempt(db.Model):
    __tablename__ = "attempts"
    id = db.Column(db.Integer, db.Identity(always=True), primary_key=True)
    user_id = db.Column(db.ForeignKey("users.id"), nullable=False)
    module_id = db.Column(db.ForeignKey("modules.id"), nullable=False)
    graine = db.Column(db.BigInteger, nullable=False)
    numero = db.Column(db.Integer, nullable=False, server_default=FetchedValue())
    seuil_applique = db.Column(db.Numeric(5, 2), nullable=False, server_default=FetchedValue())
    statut = db.Column(db.Text, nullable=False, server_default=FetchedValue(), server_onupdate=FetchedValue())
    score = db.Column(db.Numeric, server_onupdate=FetchedValue())
    debut = db.Column(db.DateTime(timezone=True), server_default=FetchedValue(), nullable=False)
    fin = db.Column(db.DateTime(timezone=True))
    module = db.relationship("Module")
    items = db.relationship("AttemptQuestion", order_by="AttemptQuestion.position")


class AttemptQuestion(db.Model):
    __tablename__ = "attempt_questions"
    id = db.Column(db.Integer, db.Identity(always=True), primary_key=True)
    attempt_id = db.Column(db.ForeignKey("attempts.id"), nullable=False)
    question_id = db.Column(db.ForeignKey("questions.id"), nullable=False)
    position = db.Column(db.Integer, nullable=False)
    poids_applique = db.Column(db.Numeric(8, 2), nullable=False, server_default=FetchedValue())
    question = db.relationship("Question")
    answer = db.relationship("Answer", uselist=False)


class Answer(db.Model):
    __tablename__ = "answers"
    id = db.Column(db.Integer, db.Identity(always=True), primary_key=True)
    attempt_question_id = db.Column(db.ForeignKey("attempt_questions.id"), nullable=False, unique=True)
    choice_id = db.Column(db.ForeignKey("choices.id"), nullable=False)
    date_sauvegarde = db.Column(db.DateTime(timezone=True), nullable=False, server_default=FetchedValue(),
                                 server_onupdate=FetchedValue())
