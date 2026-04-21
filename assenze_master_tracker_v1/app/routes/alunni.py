"""CRUD Alunni per un master."""
from flask import Blueprint, render_template, request, redirect, url_for, flash

from ..models import db, Master, Alunno

bp = Blueprint("alunni", __name__)


@bp.route("/")
def lista(master_id: int):
    master = Master.query.get_or_404(master_id)
    return render_template("alunni/list.html", master=master)


@bp.route("/nuovo", methods=["GET", "POST"])
def nuovo(master_id: int):
    master = Master.query.get_or_404(master_id)
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        cognome = request.form.get("cognome", "").strip()
        if not nome or not cognome:
            flash("Nome e cognome sono obbligatori.", "danger")
            return render_template("alunni/form.html", master=master, alunno=None, form_data=request.form)
        a = Alunno(
            master_id=master.id,
            nome=nome,
            cognome=cognome,
            email=request.form.get("email", "").strip() or None,
            matricola=request.form.get("matricola", "").strip() or None,
        )
        db.session.add(a)
        db.session.commit()
        flash(f"Alunno '{a.nome_completo}' aggiunto.", "success")
        return redirect(url_for("alunni.lista", master_id=master.id))
    return render_template("alunni/form.html", master=master, alunno=None, form_data={})


@bp.route("/<int:alunno_id>/modifica", methods=["GET", "POST"])
def modifica(master_id: int, alunno_id: int):
    master = Master.query.get_or_404(master_id)
    a = Alunno.query.get_or_404(alunno_id)
    if a.master_id != master.id:
        flash("Alunno non appartiene a questo master.", "danger")
        return redirect(url_for("alunni.lista", master_id=master.id))
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        cognome = request.form.get("cognome", "").strip()
        if not nome or not cognome:
            flash("Nome e cognome sono obbligatori.", "danger")
            return render_template("alunni/form.html", master=master, alunno=a, form_data=request.form)
        a.nome = nome
        a.cognome = cognome
        a.email = request.form.get("email", "").strip() or None
        a.matricola = request.form.get("matricola", "").strip() or None
        db.session.commit()
        flash("Alunno aggiornato.", "success")
        return redirect(url_for("alunni.lista", master_id=master.id))
    return render_template("alunni/form.html", master=master, alunno=a, form_data={
        "nome": a.nome,
        "cognome": a.cognome,
        "email": a.email or "",
        "matricola": a.matricola or "",
    })


@bp.route("/<int:alunno_id>/elimina", methods=["POST"])
def elimina(master_id: int, alunno_id: int):
    master = Master.query.get_or_404(master_id)
    a = Alunno.query.get_or_404(alunno_id)
    if a.master_id != master.id:
        flash("Alunno non appartiene a questo master.", "danger")
        return redirect(url_for("alunni.lista", master_id=master.id))
    nome = a.nome_completo
    db.session.delete(a)
    db.session.commit()
    flash(f"Alunno '{nome}' eliminato.", "success")
    return redirect(url_for("alunni.lista", master_id=master.id))
