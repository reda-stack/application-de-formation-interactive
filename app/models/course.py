from sqlalchemy.orm import column_property

from ..extensions import db
from ..services.lessons import Lesson
from .question import Choice, Question


class Module(db.Model):
    __tablename__ = "modules"
    id = db.Column(db.Integer, db.Identity(always=True), primary_key=True)
    code = db.Column(db.Text, unique=True, nullable=False)
    titre = db.Column(db.Text, nullable=False)
    contenu = db.Column(db.Text, nullable=False, default="")
    obligatoire = db.Column(db.Boolean, nullable=False, default=True)
    seuil = db.Column(db.Numeric(5, 2), nullable=False, default=70)
    max_tentatives = db.Column(db.Integer, nullable=False, default=3)
    questions_par_competence = db.Column(db.Integer, nullable=False, default=3)
    skills = db.relationship("Skill", order_by="Skill.id")
    prerequisites = db.relationship("Module", secondary="prerequisites",
            primaryjoin="Module.id==Prerequisite.module_id",
            secondaryjoin="Module.id==Prerequisite.prerequis_id", viewonly=True)


    @property
    def lesson(self):
        return Lesson.read(self)

    @property
    def quiz_ready(self):
        return bool(self.skills) and all(
            skill.available >= self.questions_par_competence for skill in self.skills
        )


class Prerequisite(db.Model):
    __tablename__ = "prerequisites"
    module_id = db.Column(db.ForeignKey("modules.id"), primary_key=True)
    prerequis_id = db.Column(db.ForeignKey("modules.id"), primary_key=True)


class Skill(db.Model):
    __tablename__ = "skills"
    id = db.Column(db.Integer, db.Identity(always=True), primary_key=True)
    module_id = db.Column(db.ForeignKey("modules.id"), nullable=False)
    libelle = db.Column(db.Text, nullable=False)
    conseil = db.Column(db.Text, nullable=False, default="")
    questions = db.relationship("Question", order_by="Question.id")
    # Une question utilisable comporte au moins deux choix et une seule réponse juste.
    available = column_property(
        db.select(db.func.count(Question.id)).where(
            Question.skill_id == id, Question.active.is_(True),
            db.select(Choice.question_id).where(Choice.question_id == Question.id)
            .group_by(Choice.question_id)
            .having(db.func.count(Choice.id) >= 2,
                    db.func.count(Choice.id).filter(Choice.correct) == 1)
            .correlate(Question).exists()
        ).correlate_except(Question).scalar_subquery()
    )
