"""Home/dashboard con l'elenco dei master."""
from flask import Blueprint, render_template

from ..models import Master

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    masters = Master.query.order_by(Master.nome).all()
    return render_template("index.html", masters=masters)
