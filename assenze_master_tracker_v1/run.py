"""Entry point dell'applicazione Assenze Master Tracker.

Avvia un server Flask locale su http://127.0.0.1:5000.
Alla prima esecuzione crea il database SQLite e, se richiesto,
popola dati demo.
"""
import webbrowser
import threading
import os

from app import create_app
from app.database import init_db

app = create_app()


def _open_browser():
    """Apre il browser sulla home dell'app dopo 1 secondo."""
    webbrowser.open_new("http://127.0.0.1:5000/")


if __name__ == "__main__":
    with app.app_context():
        init_db(seed_demo=os.environ.get("SEED_DEMO", "1") == "1")

    # Apre il browser solo se non siamo in modalità reloader (evita doppie aperture)
    if not os.environ.get("WERKZEUG_RUN_MAIN"):
        threading.Timer(1.0, _open_browser).start()

    # host 127.0.0.1 = solo locale, non esposto in rete
    app.run(host="127.0.0.1", port=5000, debug=False)
