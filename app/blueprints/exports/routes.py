from flask import Blueprint, Response, abort, send_file
from flask_login import current_user, login_required
from ...extensions import db
from ...models import Certificate, User
from ...services.certificates import render_pdf
from ...services.reports import make_csv

bp = Blueprint("exports", __name__)


@bp.get("/apprenants/<int:uid>/bilan.csv")
@login_required
def report(uid):
    if uid != current_user.id and not current_user.trainer:
        abort(403)
    if db.get_or_404(User, uid).trainer:
        abort(404)
    return Response(make_csv(uid), content_type="text/csv; charset=utf-8", headers={
        "Content-Disposition": f'attachment; filename="bilan-{uid}.csv"'})


@bp.get("/certificats/<uuid:reference>.pdf")
@login_required
def certificate(reference):
    cert = db.one_or_404(db.select(Certificate).filter_by(uuid=reference))
    if cert.user_id != current_user.id and not current_user.trainer:
        abort(403)
    response = send_file(render_pdf(cert), mimetype="application/pdf", as_attachment=True,
                         download_name=f"PyForma-{reference}.pdf")
    response.headers["Cache-Control"] = "private, no-store"
    return response
