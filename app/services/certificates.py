from pathlib import Path
from uuid import uuid4
from flask import current_app
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import landscape, A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from ..extensions import db


def render_pdf(cert):
    path = Path(current_app.instance_path) / "certificates" / f"{cert.uuid}.pdf"
    if not path.exists():
        tmp = path.with_suffix(f".{uuid4().hex}.tmp")
        try:
            draw_certificate(tmp, cert)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
    if cert.chemin_pdf != path.name:
        cert.chemin_pdf = path.name
        db.session.commit()
    return path


def draw_certificate(path, cert):
    w,h = landscape(A4)
    c = Canvas(str(path), pagesize=(w,h))
    c.setTitle("PyForma | Certificat de réussite")
    c.setStrokeColorRGB(.07,.45,.36)
    c.setLineWidth(2)
    c.rect(25,25,w-50,h-50)
    c.setFillColorRGB(.06,.42,.33)
    c.setFont("Helvetica-Bold",22)
    c.drawCentredString(w/2,492,"PyForma")
    c.setFillColorRGB(.08,.16,.22)
    c.setFont("Times-Bold",44)
    c.drawCentredString(w/2,407,"Certificat de réussite")
    c.setFont("Helvetica",15)
    c.drawCentredString(w/2,354,"Ce certificat est décerné à")
    font = "Helvetica-Bold"
    arial = Path("C:/Windows/Fonts/arialbd.ttf")
    if arial.exists():
        font = "ArialBold"
        pdfmetrics.registerFont(TTFont(font,str(arial)))
    size = min(33, 680 / max(1,pdfmetrics.stringWidth(cert.user.nom,font,1)))
    c.setFont(font,size)
    c.drawCentredString(w/2,297,cert.user.nom)
    c.setFont("Helvetica",16)
    c.drawCentredString(w/2,242,"pour avoir validé tous les modules obligatoires du parcours")
    c.setFont("Helvetica-Bold",23)
    c.drawCentredString(w/2,198,"Les bases de Python")
    c.setFont("Helvetica",12)
    c.drawCentredString(w/2,112,cert.date_emission.strftime("Délivré le %d/%m/%Y"))
    c.setFont("Courier",11)
    c.drawCentredString(w/2,80,str(cert.uuid))
    c.save()
