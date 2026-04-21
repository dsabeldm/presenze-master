"""Gestione presenze: griglia per lezione."""
from datetime import datetime, time

from flask import Blueprint, render_template, request, redirect, url_for, flash

from ..models import db, Master, Lezione, Presenza

bp = Blueprint("presenze", __name__)


def _parse_time(s: str) -> time | None:
    if not s:
        return None
    try:
        return datetime.strptime(s, "%H:%M").time()
    except ValueError:
        return None


@bp.route("/")
def index(master_id: int):
    """Redirige alla prima lezione disponibile, o mostra messaggio vuoto."""
    master = Master.query.get_or_404(master_id)
    if master.lezioni:
        return redirect(url_for("presenze.griglia",
                                master_id=master.id,
                                lezione_id=master.lezioni[0].id))
    return render_template("presenze/empty.html", master=master)


@bp.route("/lezione/<int:lezione_id>", methods=["GET", "POST"])
def griglia(master_id: int, lezione_id: int):
    master = Master.query.get_or_404(master_id)
    lezione = Lezione.query.get_or_404(lezione_id)
    if lezione.master_id != master.id:
        flash("Lezione non appartiene a questo master.", "danger")
        return redirect(url_for("master.dettaglio", master_id=master.id))

    if request.method == "POST":
        # Gestione salvataggio presenze
        salvati = 0
        # indice presenze esistenti per alunno
        presenze_map = {p.alunno_id: p for p in lezione.presenze}

        for alunno in master.alunni:
            prefix = f"alunno_{alunno.id}_"
            t_am_in = _parse_time(request.form.get(prefix + "ingresso_am", ""))
            t_am_out = _parse_time(request.form.get(prefix + "uscita_am", ""))
            t_pm_in = _parse_time(request.form.get(prefix + "ingresso_pm", ""))
            t_pm_out = _parse_time(request.form.get(prefix + "uscita_pm", ""))
            note = request.form.get(prefix + "note", "").strip()

            all_empty = all(v is None for v in (t_am_in, t_am_out, t_pm_in, t_pm_out)) and not note

            p = presenze_map.get(alunno.id)
            if all_empty:
                if p is not None:
                    db.session.delete(p)
                    salvati += 1
                continue

            if p is None:
                p = Presenza(alunno_id=alunno.id, lezione_id=lezione.id)
                db.session.add(p)
            p.ingresso_am = t_am_in
            p.uscita_am = t_am_out
            p.ingresso_pm = t_pm_in
            p.uscita_pm = t_pm_out
            p.note = note
            salvati += 1
        db.session.commit()
        flash(f"Presenze salvate ({salvati} righe aggiornate).", "success")
        return redirect(url_for("presenze.griglia", master_id=master.id, lezione_id=lezione.id))

    # GET: costruisco tabella
    presenze_map = {p.alunno_id: p for p in lezione.presenze}
    rows = []
    for alunno in master.alunni:
        rows.append({
            "alunno": alunno,
            "presenza": presenze_map.get(alunno.id),
        })

    return render_template(
        "presenze/grid.html",
        master=master,
        lezione=lezione,
        rows=rows,
        lezioni=master.lezioni,
    )
