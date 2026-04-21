"""CRUD Master."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort

from ..models import db, Master

bp = Blueprint("master", __name__)


@bp.route("/nuovo", methods=["GET", "POST"])
def nuovo():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        if not nome:
            flash("Il nome è obbligatorio.", "danger")
            return render_template("master/form.html", master=None, form_data=request.form)
        m = Master(
            nome=nome,
            descrizione=request.form.get("descrizione", "").strip(),
            monte_ore=float(request.form.get("monte_ore") or 0.0),
        )
        db.session.add(m)
        db.session.commit()
        flash(f"Master '{m.nome}' creato.", "success")
        return redirect(url_for("master.dettaglio", master_id=m.id))
    return render_template("master/form.html", master=None, form_data={})


@bp.route("/<int:master_id>")
def dettaglio(master_id: int):
    m = Master.query.get_or_404(master_id)
    return render_template("master/detail.html", master=m)


@bp.route("/<int:master_id>/modifica", methods=["GET", "POST"])
def modifica(master_id: int):
    m = Master.query.get_or_404(master_id)
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        if not nome:
            flash("Il nome è obbligatorio.", "danger")
            return render_template("master/form.html", master=m, form_data=request.form)
        m.nome = nome
        m.descrizione = request.form.get("descrizione", "").strip()
        m.monte_ore = float(request.form.get("monte_ore") or 0.0)
        db.session.commit()
        flash("Master aggiornato.", "success")
        return redirect(url_for("master.dettaglio", master_id=m.id))
    return render_template("master/form.html", master=m, form_data={
        "nome": m.nome,
        "descrizione": m.descrizione or "",
        "monte_ore": m.monte_ore,
    })


@bp.route("/<int:master_id>/elimina", methods=["POST"])
def elimina(master_id: int):
    m = Master.query.get_or_404(master_id)
    nome = m.nome
    db.session.delete(m)
    db.session.commit()
    flash(f"Master '{nome}' eliminato.", "success")
    return redirect(url_for("main.index"))
