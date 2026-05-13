import sqlite3
from pathlib import Path


def get_connection(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS classes (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            nome               TEXT NOT NULL,
            monte_ore          REAL NOT NULL DEFAULT 400,
            soglia_percentuale REAL NOT NULL DEFAULT 80.0
        );

        CREATE TABLE IF NOT EXISTS students (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            class_id  INTEGER NOT NULL REFERENCES classes(id) ON DELETE CASCADE,
            nome      TEXT NOT NULL,
            cognome   TEXT NOT NULL,
            matricola TEXT NOT NULL DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS sessions (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            class_id           INTEGER NOT NULL REFERENCES classes(id) ON DELETE CASCADE,
            data               TEXT NOT NULL,
            ora_inizio         TEXT NOT NULL DEFAULT '09:00',
            ora_uscita_pranzo  TEXT NOT NULL DEFAULT '13:00',
            ora_rientro_pranzo TEXT NOT NULL DEFAULT '14:00',
            ora_fine           TEXT NOT NULL DEFAULT '18:00'
        );

        CREATE TABLE IF NOT EXISTS attendance (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id         INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
            student_id         INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
            ora_ingresso       TEXT,
            ora_uscita_pranzo  TEXT,
            ora_rientro_pranzo TEXT,
            ora_uscita         TEXT,
            assente            INTEGER NOT NULL DEFAULT 0,
            UNIQUE(session_id, student_id)
        );
    """)
    conn.commit()
    # Migration for existing DBs
    cols = [row[1] for row in conn.execute("PRAGMA table_info(students)")]
    if "matricola" not in cols:
        conn.execute("ALTER TABLE students ADD COLUMN matricola TEXT NOT NULL DEFAULT ''")
        conn.commit()
