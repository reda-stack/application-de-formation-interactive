import click
from sqlalchemy import text
from .extensions import db
from .models import User


def register(app):
    @app.cli.command("verifier-base")
    def check():
        """Contrôle de la connexion, sans écriture."""
        row = db.session.execute(text("""
            SELECT current_database(), current_user, inet_server_port(),
            (SELECT count(*) FROM users), (SELECT count(*) FROM modules),
            (SELECT count(*) FROM questions), (SELECT count(*) FROM attempts)
        """)).one()
        click.echo("%s | %s | port %s | %s comptes, %s modules, %s questions, %s tentatives" % tuple(row))

    @app.cli.command("creer-formateur")
    @click.option("--nom", prompt="Nom complet")
    @click.option("--email", prompt="Adresse e-mail")
    @click.password_option(prompt="Mot de passe (12 caractères minimum)", confirmation_prompt="Confirmez")
    def create_trainer(nom, email, password):
        """Créer un compte formateur depuis le poste administrateur."""
        if not nom.strip() or "@" not in email or len(password) < 12:
            raise click.ClickException("Nom, adresse ou mot de passe invalide.")
        if User.by_email(email):
            raise click.ClickException("Cette adresse est déjà utilisée.")
        user = User(nom=nom.strip(), email=email.strip().lower(), role="formateur")
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo("Vous pouvez vous connecter à votre espace formateur.")

    @app.cli.command("activer-demo")
    @click.option("--numero", type=click.IntRange(1,10), prompt="Numero du profil (1 a 10)")
    @click.password_option(prompt="Mot de passe (12 caracteres minimum)", confirmation_prompt="Confirmez")
    def activate(numero, password):
        """Ouvre un profil fictif existant, sans remplacer un mot de passe."""
        user = User.by_email(f"a{numero:02}@example.invalid")
        if not user or user.trainer or user.actif or user.mot_de_passe_hache:
            raise click.ClickException("Profil absent ou deja active.")
        if len(password)<12:
            raise click.ClickException("12 caracteres minimum.")
        user.set_password(password)
        user.actif = True
        db.session.commit()
        click.echo(f"Compte active. Identifiant : {user.email}")
