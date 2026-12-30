from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField
from wtforms.validators import InputRequired, Length, Regexp, EqualTo

required = InputRequired(message="Champ obligatoire.")


class LoginForm(FlaskForm):
    email = StringField("Adresse e-mail", validators=[required, Length(max=254)])
    password = PasswordField("Mot de passe", validators=[required, Length(max=256)])


class RegistrationForm(LoginForm):
    nom = StringField("Nom complet", filters=[lambda x: (x or "").strip()],
                      validators=[Length(min=2, max=100, message="Saisissez entre 2 et 100 caractères.")])
    email = StringField("Adresse e-mail", validators=[required, Length(max=254),
            Regexp(r"^[^@\s]+@[^@\s]+\.[^@\s]+$",message="Adresse e-mail invalide.")])
    password = PasswordField("Mot de passe", validators=[required,
            Length(min=10, max=256, message="Utilisez au moins 10 caractères.")])
    confirm = PasswordField("Confirmer le mot de passe",
                            validators=[required, EqualTo("password", message="Les mots de passe diffèrent.")])
