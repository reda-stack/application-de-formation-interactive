from dataclasses import asdict, fields

from flask import Blueprint, abort, render_template, flash, redirect, url_for, request
from flask_login import current_user, login_required
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from ...extensions import db
from ...models import Module, Question, Skill, User, Attempt, Choice, Prerequisite, Certificate
from ...services.analytics import group, modules
from ...services.grading import feedback
from ...services.progression import progress
from ...services.lessons import Lesson, revision
from .forms import LessonForm, NewModuleForm, SettingsForm, QuestionForm

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.before_request
@login_required
def check_trainer():
    if not current_user.trainer:
        abort(403)


@bp.get("/apprenants")
def users():
    return render_template("admin/users.html", people=group())


@bp.get("/apprenants/<int:uid>")
def learner(uid):
    user = db.get_or_404(User, uid)
    if user.trainer:
        abort(404)
    attempts = db.session.scalars(db.select(Attempt).filter_by(user_id=uid)
                                 .order_by(Attempt.debut.desc(), Attempt.id.desc())).all()
    cert = db.session.scalar(db.select(Certificate).filter_by(user_id=uid))
    return render_template("admin/learner.html", student=user, progress=progress(uid),
                           attempts=attempts, scores={a.id:feedback(a.id) for a in attempts if a.fin}, cert=cert)


@bp.post("/apprenants/<int:uid>/statut")
def switch(uid):
    user = db.get_or_404(User, uid)
    if user.trainer or not user.mot_de_passe_hache:
        abort(403)
    if request.form.get("actif") not in ("0","1"):
        abort(400)
    user.actif = request.form["actif"] == "1"
    db.session.commit()
    flash("Accès mis à jour.")
    return redirect(url_for("admin.learner", uid=uid))


@bp.get("/modules")
def courses():
    return render_template("admin/modules.html", modules=modules())


def _module_editor(form, module=None):
    return render_template("admin/module_form.html", form=form, module=module)


def _save_lesson(form, module):
    module.titre = form.titre.data
    lesson = Lesson(**{f.name: form[f.name].data for f in fields(Lesson)})
    module.contenu = lesson.encode()


@bp.route("/modules/nouveau", methods=["GET", "POST"])
def new_module():
    form = NewModuleForm()
    form.prerequis.choices = [(m.id, m.titre) for m in modules() if m.quiz_ready]
    if not form.validate_on_submit():
        return _module_editor(form)

    # Même verrou que pour la modification des prérequis, y compris en cas de double envoi.
    db.session.execute(text("SELECT pg_advisory_xact_lock(24191716)"))
    existing = db.session.execute(db.select(Module.code, Module.titre)).all()
    if any(title.strip().casefold() == form.titre.data.casefold() for _, title in existing):
        form.titre.errors.append("Ce titre existe déjà. Modifiez le module ou choisissez un autre titre.")
        return _module_editor(form)
    last = max((int(code[1:]) for code, _ in existing
                if code.startswith("M") and code[1:].isdecimal()), default=0)
    module = Module(code=f"M{last+1}", obligatoire=False, seuil=form.seuil.data,
                    max_tentatives=form.max_tentatives.data,
                    questions_par_competence=form.questions_par_competence.data)
    _save_lesson(form, module)
    module.skills = [Skill(libelle=name, conseil=f"Revoir la compétence « {name} ».")
                     for name in form.names]
    db.session.add(module)
    db.session.flush()
    mid = module.id
    db.session.add_all(Prerequisite(module_id=mid, prerequis_id=pid)
                       for pid in set(form.prerequis.data))
    db.session.commit()
    flash("Module publié. Ajoutez les questions de chaque compétence pour activer le quiz.")
    return redirect(url_for("admin.courses", _anchor=f"module-{mid}"))


@bp.route("/modules/<int:mid>/contenu", methods=["GET", "POST"])
def edit_module(mid):
    module = db.get_or_404(Module, mid)
    if request.method == "GET":
        form = LessonForm(titre=module.titre, revision=revision(module), **asdict(module.lesson))
    else:
        form = LessonForm()
        if form.validate_on_submit():
            db.session.execute(text("SELECT pg_advisory_xact_lock(24191716)"))
            db.session.refresh(module, with_for_update=True)
            if form.revision.data != revision(module):
                flash("Ce module a changé depuis son ouverture. Copiez vos modifications et "
                      "rouvrez l’éditeur pour consulter la dernière version.", "error")
                return _module_editor(form, module), 409
            titles = db.session.scalars(db.select(Module.titre).where(Module.id != mid))
            if any(title.strip().casefold() == form.titre.data.casefold() for title in titles):
                form.titre.errors.append("Un autre module porte déjà ce titre.")
            else:
                _save_lesson(form, module)
                db.session.commit()
                flash("Contenu enregistré. Les apprenants voient la nouvelle version du cours.")
                return redirect(url_for("admin.courses", _anchor=f"module-{mid}"))
    return _module_editor(form, module)


@bp.post("/modules/<int:mid>")
def update(mid):
    form = SettingsForm()
    if not form.validate_on_submit():
        abort(400)
    db.session.execute(text("SELECT pg_advisory_xact_lock(24191716)"))
    m = db.get_or_404(Module, mid)
    m.seuil = form.seuil.data
    m.max_tentatives = form.max_tentatives.data
    if "titre" in request.form:
        title = request.form["titre"].strip()
        if not title or len(title)>100 or "\0" in title:
            abort(400)
        others = db.session.scalars(db.select(Module.titre).where(Module.id != mid))
        if any(other.strip().casefold() == title.casefold() for other in others):
            abort(400)
        m.titre = title
    if "change_prerequisites" in request.form:
        wanted = set(request.form.getlist("prerequis", type=int))
        valid = {other.id for other in modules() if other.id != mid and other.quiz_ready}
        if not wanted <= valid:
            abort(400)
        old = {pre.id for pre in m.prerequisites}
        for key in old-wanted:
            db.session.delete(db.session.get(Prerequisite, (mid,key)))
        for key in wanted-old:
            db.session.add(Prerequisite(module_id=mid,prerequis_id=key))
    try:
        db.session.flush()
        blocked = db.session.scalar(text("""
            SELECT EXISTS(SELECT 1 FROM v_progression
                          WHERE etat='verrouille' AND essai_ouvert IS NOT NULL)
        """))
        if blocked:
            db.session.rollback()
            flash("Ce prérequis bloquerait une tentative en cours. Modifications annulées.", "error")
        else:
            db.session.commit()
            flash("Paramètres enregistrés pour les prochains essais.")
    except DBAPIError as exc:
        db.session.rollback()
        if getattr(exc.orig,"sqlstate",None) != "P0001":
            raise
        flash("Modification refusée. Les prérequis ne doivent pas former une boucle.", "error")
    return redirect(url_for("admin.courses"))


@bp.get("/questions")
def questions():
    return render_template("admin/questions.html", modules=modules())


@bp.route("/questions/nouvelle", methods=["GET", "POST"])
@bp.route("/questions/<int:qid>", methods=["GET", "POST"])
def edit_question(qid=None):
    old = None
    if qid:
        old = db.session.scalar(db.select(Question).filter_by(id=qid,active=True).with_for_update())
        if not old:
            abort(409)
    form = QuestionForm(obj=old)
    if old and request.method == "GET":
        for pos, choice in enumerate(old.choices,1):
            form[f"option{pos}"].data=choice.texte
            if choice.correct:
                form.solution.data=pos
    if request.method == "POST":
        choices=[form[f"option{i}"].data for i in range(1,4)]
        skill_id = old.skill_id if old else request.form.get("skill_id",type=int)
        if not skill_id or not db.session.get(Skill,skill_id):
            abort(400)
        if form.validate_on_submit() and len({s.casefold() for s in choices})==3:
            if old:
                old.active=False
            question=Question(skill_id=skill_id, enonce=form.enonce.data, poids=form.poids.data,
                              explication=form.explication.data, version=old.version+1 if old else 1)
            question.choices=[Choice(texte=value,correct=(pos==form.solution.data))
                              for pos,value in enumerate(choices,1)]
            db.session.add(question)
            db.session.commit()
            flash("La question est prête pour les prochains quiz.")
            return redirect(url_for("admin.questions", _anchor=f"module-{db.session.get(Skill, skill_id).module_id}"))
        flash("Vérifiez les champs et proposez trois réponses différentes.", "error")
    selected = (old.skill_id if old else request.form.get("skill_id", type=int)
                if request.method == "POST" else request.args.get("skill_id", type=int))
    return render_template("admin/question_form.html", modules=modules(), old=old, form=form,
                           selected=selected)
