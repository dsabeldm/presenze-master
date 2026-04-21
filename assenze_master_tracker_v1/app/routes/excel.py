"""Route per export/import Excel di un master."""
from datetime import datetime
from io import BytesIO

from flask import Blueprint, send_file, request, redirect, url_for, flash, render_template

from ..models import Master
from ..services.excel_io import export_master, import_master

bp = Blueprint("excel", __name__)


@bp.route("/export")
def export(master_id: int):
    master = Master.query.get_or_404(master_id)
    data = export_master(master)
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in master.nome)
    filename = f"{safe_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    return send_file(
        BytesIO(data),
        as_attachment=True,
        download_name=filename,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@bp.route("/import", methods=["GET", "POST"])
def importa(master_id: int):
    master = Master.query.get_or_404(master_id)
    if request.method == "POST":
        f = request.files.get("file")
        if not f or f.filename == "":
            flash("Seleziona un file .xlsx da importare.", "danger")
            return render_template("master/import.html", master=master)
        if not f.filename.lower().endswith(".xlsx"):
            flash("Il file deve essere in formato .xlsx", "danger")
            return render_template("master/import.html", master=master)
        try:
            import_master(f.stream, target_master=master)
        except Exception as e:
            flash(f"Errore durante l'import: {e}", "danger")
            return render_template("master/import.html", master=master)
        flash(f"Master '{master.nome}' aggiornato con i dati importati.", "success")
        return redirect(url_for("master.dettaglio", master_id=master.id))
    return render_template("master/import.html", master=master)
