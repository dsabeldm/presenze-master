"""Report per master e per alunno."""
from flask import Blueprint, render_template

from ..models import Master, Alunno
from ..services.ore import riepilogo_alunno, riepilogo_master

bp = Blueprint("report", __name__)


@bp.route("/")
def master_overview(master_id: int):
    master = Master.query.get_or_404(master_id)
    riepiloghi = riepilogo_master(master)
    # Totali aggregati (solo informativi)
    ore_agg = sum(r["ore_totali"] for r in riepiloghi)
    ass_agg = sum(r["assenze"] for r in riepiloghi)
    return render_template(
        "report/master.html",
        master=master,
        riepiloghi=riepiloghi,
        ore_aggregate=ore_agg,
        assenze_aggregate=ass_agg,
    )


@bp.route("/alunno/<int:alunno_id>")
def alunno_detail(master_id: int, alunno_id: int):
    master = Master.query.get_or_404(master_id)
    alunno = Alunno.query.get_or_404(alunno_id)
    if alunno.master_id != master.id:
        return "Alunno non appartiene a questo master", 404
    r = riepilogo_alunno(alunno, master)
    return render_template("report/alunno.html", master=master, riepilogo=r)
