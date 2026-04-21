"""Flask application factory."""
import os

from flask import Flask

from .models import db


def create_app() -> Flask:
    app = Flask(__name__, instance_relative_config=False)

    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    data_dir = os.path.join(base_dir, "data")
    os.makedirs(data_dir, exist_ok=True)

    db_path = os.path.join(data_dir, "db.sqlite")

    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-local-secret-change-if-needed"),
        SQLALCHEMY_DATABASE_URI=f"sqlite:///{db_path}",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        MAX_CONTENT_LENGTH=32 * 1024 * 1024,  # 32 MB per import Excel
    )

    db.init_app(app)

    # Registrazione blueprint
    from .routes.main import bp as main_bp
    from .routes.master import bp as master_bp
    from .routes.alunni import bp as alunni_bp
    from .routes.lezioni import bp as lezioni_bp
    from .routes.presenze import bp as presenze_bp
    from .routes.report import bp as report_bp
    from .routes.excel import bp as excel_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(master_bp, url_prefix="/master")
    app.register_blueprint(alunni_bp, url_prefix="/master/<int:master_id>/alunni")
    app.register_blueprint(lezioni_bp, url_prefix="/master/<int:master_id>/lezioni")
    app.register_blueprint(presenze_bp, url_prefix="/master/<int:master_id>/presenze")
    app.register_blueprint(report_bp, url_prefix="/master/<int:master_id>/report")
    app.register_blueprint(excel_bp, url_prefix="/master/<int:master_id>/excel")

    # Filtri Jinja utili
    @app.template_filter("ore_hhmm")
    def ore_hhmm(valore):
        """Converte ore decimali in stringa HH:MM."""
        if valore is None:
            return ""
        try:
            ore_int = int(valore)
            minuti = int(round((float(valore) - ore_int) * 60))
            if minuti == 60:
                ore_int += 1
                minuti = 0
            return f"{ore_int:02d}:{minuti:02d}"
        except (ValueError, TypeError):
            return ""

    @app.template_filter("ora_str")
    def ora_str(t):
        return t.strftime("%H:%M") if t else ""

    @app.template_filter("data_it")
    def data_it(d):
        return d.strftime("%d/%m/%Y") if d else ""

    return app
