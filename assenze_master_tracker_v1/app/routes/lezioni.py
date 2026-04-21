"""CRUD Lezioni per un master + generazione massiva da range."""
from datetime import datetime, date, timedelta, time

from flask import Blueprint, render_template, request, redirect, url_for, flash

from ..models import db, Master, Lezione

bp = Blueprint("lezioni", __name__)


def _parse_date(s: str) -> date | None:
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def _parse_time(s: str) -> time | None:
    if not s:
        return None
    try:
        return datetime.strptime(s, "%H:%M").time()
    except ValueError:
        return None


@bp.route("/")
def lista(master_id: int):
    master = Master.query.get_or_404(master_id)
    return render_template("lezioni/list.html", master=master)


@bp.route("/nuova", methods=["GET", "POST"])
def nuova(master_id: int):
    master = Master.query.get_or_404(master_id)
    if request.method == "POST":
        d = _parse_date(request.form.get("data", ""))
        if d is None:
            flash("Data non valida.", "danger")
            return render_template("lezioni/form.html", master=master, lezione=None, form_data=request.form)
        # duplicato?
        if Lezione.query.filter_by(master_id=master.id, data=d).first():
            flash(f"Esiste già una lezione per la data {d.strftime('%d/%m/%Y')}.", "danger")
            return render_template("lezioni/form.html", master=master, lezione=None, form_data=request.form)
        l = Lezione(
            master_id=master.id,
            data=d,
            ora_inizio=_parse_time(request.form.get("ora_inizio", "")),
            ora_fine=_parse_time(request.form.get("ora_fine", "")),
            note=request.form.get("note", "").strip(),
        )
        db.session.add(l)
        db.session.commit()
        flash(f"Lezione del {d.strftime('%d/%m/%Y')} creata.", "success")
        return redirect(url_for("lezioni.lista", master_id=master.id))
    return render_template("lezioni/form.html", master=master, lezione=None, form_data={})


@bp.route("/<int:lezione_id>/modifica", methods=["GET", "POST"])
def modifica(master_id: int, lezione_id: int):
    master = Master.query.get_or_404(master_id)
    l = Lezione.query.get_or_404(lezione_id)
    if l.master_id != master.id:
        flash("Lezione non appartiene a questo master.", "danger")
        return redirect(url_for("lezioni.lista", master_id=master.id))
    if request.method == "POST":
        d = _parse_date(request.form.get("data", ""))
        if d is None:
            flash("Data non valida.", "danger")
            return render_template("lezioni/form.html", master=master, lezione=l, form_data=request.form)
        # duplicato su altra lezione?
        dup = Lezione.query.filter_by(master_id=master.id, data=d).first()
        if dup and dup.id != l.id:
            flash(f"Esiste già una lezione per la data {d.strftime('%d/%m/%Y')}.", "danger")
            return render_template("lezioni/form.html", master=master, lezione=l, form_data=request.form)
        l.data = d
        l.ora_inizio = _parse_time(request.form.get("ora_inizio", ""))
        l.ora_fine = _parse_time(request.form.get("ora_fine", ""))
        l.note = request.form.get("note", "").strip()
        db.session.commit()
        flash("Lezione aggiornata.", "success")
        return redirect(url_for("lezioni.lista", master_id=master.id))
    return render_template("lezioni/form.html", master=master, lezione=l, form_data={
        "data": l.data.strftime("%Y-%m-%d") if l.data else "",
        "ora_inizio": l.ora_inizio.strftime("%H:%M") if l.ora_inizio else "",
        "ora_fine": l.ora_fine.strftime("%H:%M") if l.ora_fine else "",
        "note": l.note or "",
    })


@bp.route("/<int:lezione_id>/elimina", methods=["POST"])
def elimina(master_id: int, lezione_id: int):
    master = Master.query.get_or_404(master_id)
    l = Lezione.query.get_or_404(lezione_id)
    if l.master_id != master.id:
        flash("Lezione non appartiene a questo master.", "danger")
        return redirect(url_for("lezioni.lista", master_id=master.id))
    d_str = l.data.strftime("%d/%m/%Y")
    db.session.delete(l)
    db.session.commit()
    flash(f"Lezione del {d_str} eliminata.", "success")
    return redirect(url_for("lezioni.lista", master_id=master.id))


@bp.route("/genera", methods=["GET", "POST"])
def genera(master_id: int):
    """Genera un blocco di lezioni da range data_inizio/data_fine + giorni della settimana."""
    master = Master.query.get_or_404(master_id)
    if request.method == "POST":
        d_start = _parse_date(request.form.get("data_inizio", ""))
        d_end = _parse_date(request.form.get("data_fine", ""))
        if not d_start or not d_end or d_end < d_start:
            flash("Range date non valido.", "danger")
            return render_template("lezioni/generate.html", master=master, form_data=request.form)
        giorni = [int(x) for x in request.form.getlist("giorni")]
        if not giorni:
            flash("Seleziona almeno un giorno della settimana.", "danger")
            return render_template("lezioni/generate.html", master=master, form_data=request.form)
        ora_inizio = _parse_time(request.form.get("ora_inizio", ""))
        ora_fine = _parse_time(request.form.get("ora_fine", ""))

        esistenti = {l.data for l in master.lezioni}
        creati = 0
        d = d_start
        while d <= d_end:
            if d.weekday() in giorni and d not in esistenti:
                db.session.add(Lezione(
                    master_id=master.id,
                    data=d,
                    ora_inizio=ora_inizio,
                    ora_fine=ora_fine,
                ))
                creati += 1
            d += timedelta(days=1)
        db.session.commit()
        flash(f"Create {creati} lezioni.", "success")
        return redirect(url_for("lezioni.lista", master_id=master.id))
    return render_template("lezioni/generate.html", master=master, form_data={})
