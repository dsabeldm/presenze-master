import sys
from pathlib import Path
import sqlite3

from presenze_master.db import get_connection, init_db
from presenze_master.gui.app import App


def main():
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).parent
    else:
        base = Path(__file__).parent.parent

    db_path = base / "presenze_master.db"
    conn = get_connection(db_path)
    init_db(conn)

    app = App(conn)
    app.mainloop()


if __name__ == "__main__":
    main()
