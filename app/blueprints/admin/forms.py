from decimal import Decimal
from flask_wtf import FlaskForm
from wtforms import (BooleanField, DecimalField, HiddenField, IntegerField, SelectMultipleField,
                     StringField, TextAreaField)
from wtforms.validators import InputRequired, NumberRange, Length, ValidationError


class SettingsForm(FlaskForm):
    seuil = DecimalField("Seuil en %", validators=[InputRequired(), NumberRange(0, 100)])
    max_tentatives = IntegerField("Essais maximum", validators=[InputRequired(), NumberRange(min=1, max=100)])


def words(limit):
    return StringField(filters=[lambda s: (s or "").strip()],
                       validators=[Length(min=1, max=limit, message=f"De 1 à {limit} caractères.") ])


class QuestionForm(FlaskForm):
    enonce = words(800)
    explication = words(1500)
    poids = DecimalField(validators=[InputRequired(), NumberRange(Decimal("0.01"), 999999)])
    option1 = words(400)
    option2 = words(400)
    option3 = words(400)
    solution = IntegerField(validators=[InputRequired(), NumberRange(1, 3)])

def clean_lines(value):
    return (value or "").replace("\r\n", "\n").replace("\r", "\n").strip("\n")


def lesson_text(label, limit, required=False):
    def check(form, field):
        if required and not field.data.strip():
            raise ValidationError("Ce champ est obligatoire.")
        if "\0" in field.data:
            raise ValidationError("Retirez les caractères nuls de ce texte.")
        if len(field.data) > limit:
            raise ValidationError(f"Limitez ce texte à {limit} caractères.")
    return TextAreaField(label, filters=[clean_lines], validators=[check],
                         render_kw={"maxlength": limit, "required": required})


class LessonForm(FlaskForm):
    titre = StringField("Titre du module", filters=[lambda v: (v or "").strip()],
                        validators=[Length(min=1, max=100, message="Indiquez un titre de 1 à 100 caractères.")])
    sous_titre = StringField("Titre de la leçon", filters=[lambda v: (v or "").strip()],
                             validators=[Length(max=150, message="150 caractères maximum.")])
    contenu = lesson_text("Contenu du cours", 40000, required=True)
    exemple = lesson_text("Exemple Python", 12000)
    exercice = lesson_text("Énoncé de l’exercice", 8000)
    solution = lesson_text("Solution", 12000)
    solution_code = BooleanField("Afficher la solution sous forme de code")
    revision = HiddenField()

    def validate_titre(self, field):
        if "\0" in field.data:
            raise ValidationError("Retirez les caractères nuls du titre.")

    validate_sous_titre = validate_titre

    def validate_solution(self, field):
        if field.data.strip() and not self.exercice.data.strip():
            raise ValidationError("Ajoutez l’énoncé correspondant à cette solution.")


class NewModuleForm(LessonForm):
    competences = lesson_text("Compétences évaluées", 2000)
    questions_par_competence = IntegerField("Questions par compétence", default=3,
        validators=[NumberRange(1, 30, message="Choisissez entre 1 et 30 questions.")])
    seuil = DecimalField("Seuil de réussite (%)", default=70,
        validators=[NumberRange(0, 100, message="Indiquez un pourcentage compris entre 0 et 100.")])
    max_tentatives = IntegerField("Essais maximum", default=3,
        validators=[NumberRange(1, 100, message="Indiquez entre 1 et 100 essais.")])
    prerequis = SelectMultipleField("Prérequis", coerce=int, choices=[])

    @property
    def names(self):
        return [s.strip() for s in self.competences.data.splitlines() if s.strip()] or [self.titre.data]

    def validate_competences(self, field):
        names = self.names
        if len(names) > 10 or any(len(name) > 100 for name in names):
            raise ValidationError("Indiquez au maximum 10 compétences de 100 caractères chacune.")
        if len({name.casefold() for name in names}) != len(names):
            raise ValidationError("Utilisez un nom différent pour chaque compétence.")

