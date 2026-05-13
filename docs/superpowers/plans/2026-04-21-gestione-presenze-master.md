# Gestione Presenze Master — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** App desktop Python per gestire presenze studenti su più master, con tracciamento orario, pausa pranzo, report e export Excel.

**Architecture:** CustomTkinter GUI + SQLite locale via sqlite3 built-in. Logica separata dalla GUI in moduli puri testabili. Excel gestito da openpyxl.

**Tech Stack:** Python 3.10+, customtkinter, openpyxl, pyinstaller, pytest

---

## Struttura file

```
presenze_master/
  main.py              # Entry point: init DB, avvia GUI
  db.py                # Connessione SQLite, creazione schema
  models.py            # Dataclass + CRUD per classes/students/sessions/attendance
  logic.py             # Calcolo ore effettive, report studente
  excel.py             # Export/Import .xlsx
  gui/
    __init__.py        # (vuoto)
    app.py             # MainApp: finestra principale + sidebar classi
    tab_studenti.py    # Tab gestione studenti
    tab_sessioni.py    # Tab gestione sessioni
    tab_presenze.py    # Tab inserimento presenze
    tab_report.py      # Tab report + export
    dialogs.py         # Dialog: nuovo master, aggiungi studente, aggiungi sessione
tests/
  conftest.py          # DB in-memory fixture
  test_models.py       # CRUD tests
  test_logic.py        # Calcolo ore e report
  test_excel.py        # Export/import round-trip
presenze_master.spec   # PyInstaller spec
```

---

## Task 1: Setup progetto

**Files:**
- Create: `presenze_master/` (directory)
- Create: `tests/` (directory)
- Create: `requirements.txt`

- [x] **Step 1: Crea struttura directory**

```bash
cd "C:/Users/Daniele Sabella/Downloads/home"
mkdir -p presenze_master/gui tests
touch presenze_master/__init__.py presenze_master/gui/__init__.py
```

- [x] **Step 2: Crea requirements.txt**

```
customtkinter>=5.2.0
openpyxl>=3.1.0
pyinstaller>=6.0.0
pytest>=8.0.0
```

- [x] **Step 3: Installa dipendenze**

```bash
pip install customtkinter openpyxl pyinstaller pytest
```

Expected output: `Successfully installed ...` per ciascun pacchetto.

- [x] **Step 4: Commit**

```bash
git add requirements.txt presenze_master/ tests/
git commit -m "chore: setup project structure"
```

---

## Task 2: Database — schema e connessione

**Files:**
- Create: `presenze_master/db.py`
- Create: `tests/conftest.py`

- [x] **Step 1: Scrivi test schema**

`tests/conftest.py`:
```python
import sqlite3
import pytest
from presenze_master.db import init_db

@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    init_db(c)
    yield c
    c.close()
```

`tests/test_models.py` (parte iniziale — verifica schema):
```python
def test_schema_tables(conn):
    tables = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    )}
    assert {"classes", "students", "sessions", "attendance"} <= tables
```

- [x] **Step 2: Esegui test — deve fallire**

```bash
pytest tests/test_models.py::test_schema_tables -v
```

Expected: `FAILED` — ModuleNotFoundError o tabelle mancanti.

- [x] **Step 3: Implementa db.py**

```python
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
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            class_id INTEGER NOT NULL REFERENCES classes(id) ON DELETE CASCADE,
            nome     TEXT NOT NULL,
            cognome  TEXT NOT NULL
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
```

- [x] **Step 4: Esegui test — deve passare**

```bash
pytest tests/test_models.py::test_schema_tables -v
```

Expected: `PASSED`.

- [x] **Step 5: Commit**

```bash
git add presenze_master/db.py tests/conftest.py tests/test_models.py
git commit -m "feat: database schema and connection"
```

---

## Task 3: Models — CRUD

**Files:**
- Create: `presenze_master/models.py`
- Modify: `tests/test_models.py`

- [x] **Step 1: Aggiungi test CRUD**

Aggiungi a `tests/test_models.py`:
```python
from presenze_master.models import (
    create_class, get_classes, update_class, delete_class,
    create_student, get_students, delete_student,
    create_session, get_sessions, delete_session,
    upsert_attendance, get_attendance,
)

def test_class_crud(conn):
    cls_id = create_class(conn, nome="Master AI", monte_ore=400, soglia=80.0)
    classes = get_classes(conn)
    assert len(classes) == 1
    assert classes[0]["nome"] == "Master AI"

    update_class(conn, cls_id, nome="Master ML", monte_ore=300, soglia=75.0)
    classes = get_classes(conn)
    assert classes[0]["nome"] == "Master ML"
    assert classes[0]["monte_ore"] == 300

    delete_class(conn, cls_id)
    assert get_classes(conn) == []

def test_student_crud(conn):
    cls_id = create_class(conn, nome="Master", monte_ore=400, soglia=80.0)
    sid = create_student(conn, class_id=cls_id, nome="Mario", cognome="Rossi")
    students = get_students(conn, cls_id)
    assert len(students) == 1
    assert students[0]["cognome"] == "Rossi"
    delete_student(conn, sid)
    assert get_students(conn, cls_id) == []

def test_session_crud(conn):
    cls_id = create_class(conn, nome="Master", monte_ore=400, soglia=80.0)
    sess_id = create_session(conn, class_id=cls_id, data="2026-01-10")
    sessions = get_sessions(conn, cls_id)
    assert len(sessions) == 1
    assert sessions[0]["data"] == "2026-01-10"
    assert sessions[0]["ora_inizio"] == "09:00"
    delete_session(conn, sess_id)
    assert get_sessions(conn, cls_id) == []

def test_attendance_upsert(conn):
    cls_id = create_class(conn, nome="Master", monte_ore=400, soglia=80.0)
    sid = create_student(conn, class_id=cls_id, nome="Mario", cognome="Rossi")
    sess_id = create_session(conn, class_id=cls_id, data="2026-01-10")
    upsert_attendance(conn, session_id=sess_id, student_id=sid,
                      ora_ingresso="10:00", ora_uscita_pranzo=None,
                      ora_rientro_pranzo=None, ora_uscita=None, assente=False)
    rows = get_attendance(conn, sess_id)
    assert len(rows) == 1
    assert rows[0]["ora_ingresso"] == "10:00"

    # Update stesso record
    upsert_attendance(conn, session_id=sess_id, student_id=sid,
                      ora_ingresso=None, ora_uscita_pranzo=None,
                      ora_rientro_pranzo=None, ora_uscita=None, assente=True)
    rows = get_attendance(conn, sess_id)
    assert rows[0]["assente"] == 1
```

- [x] **Step 2: Esegui test — deve fallire**

```bash
pytest tests/test_models.py -v
```

Expected: `FAILED` — ImportError da models.

- [x] **Step 3: Implementa models.py**

```python
import sqlite3
from typing import Optional


def create_class(conn, nome: str, monte_ore: float, soglia: float) -> int:
    cur = conn.execute(
        "INSERT INTO classes (nome, monte_ore, soglia_percentuale) VALUES (?,?,?)",
        (nome, monte_ore, soglia)
    )
    conn.commit()
    return cur.lastrowid


def get_classes(conn) -> list:
    return [dict(r) for r in conn.execute("SELECT * FROM classes ORDER BY nome")]


def update_class(conn, class_id: int, nome: str, monte_ore: float, soglia: float) -> None:
    conn.execute(
        "UPDATE classes SET nome=?, monte_ore=?, soglia_percentuale=? WHERE id=?",
        (nome, monte_ore, soglia, class_id)
    )
    conn.commit()


def delete_class(conn, class_id: int) -> None:
    conn.execute("DELETE FROM classes WHERE id=?", (class_id,))
    conn.commit()


def create_student(conn, class_id: int, nome: str, cognome: str) -> int:
    cur = conn.execute(
        "INSERT INTO students (class_id, nome, cognome) VALUES (?,?,?)",
        (class_id, nome, cognome)
    )
    conn.commit()
    return cur.lastrowid


def get_students(conn, class_id: int) -> list:
    return [dict(r) for r in conn.execute(
        "SELECT * FROM students WHERE class_id=? ORDER BY cognome, nome",
        (class_id,)
    )]


def delete_student(conn, student_id: int) -> None:
    conn.execute("DELETE FROM students WHERE id=?", (student_id,))
    conn.commit()


def create_session(conn, class_id: int, data: str,
                   ora_inizio: str = "09:00",
                   ora_uscita_pranzo: str = "13:00",
                   ora_rientro_pranzo: str = "14:00",
                   ora_fine: str = "18:00") -> int:
    cur = conn.execute(
        """INSERT INTO sessions
           (class_id, data, ora_inizio, ora_uscita_pranzo, ora_rientro_pranzo, ora_fine)
           VALUES (?,?,?,?,?,?)""",
        (class_id, data, ora_inizio, ora_uscita_pranzo, ora_rientro_pranzo, ora_fine)
    )
    conn.commit()
    return cur.lastrowid


def get_sessions(conn, class_id: int) -> list:
    return [dict(r) for r in conn.execute(
        "SELECT * FROM sessions WHERE class_id=? ORDER BY data",
        (class_id,)
    )]


def update_session(conn, session_id: int, data: str,
                   ora_inizio: str, ora_uscita_pranzo: str,
                   ora_rientro_pranzo: str, ora_fine: str) -> None:
    conn.execute(
        """UPDATE sessions SET data=?, ora_inizio=?, ora_uscita_pranzo=?,
           ora_rientro_pranzo=?, ora_fine=? WHERE id=?""",
        (data, ora_inizio, ora_uscita_pranzo, ora_rientro_pranzo, ora_fine, session_id)
    )
    conn.commit()


def delete_session(conn, session_id: int) -> None:
    conn.execute("DELETE FROM sessions WHERE id=?", (session_id,))
    conn.commit()


def upsert_attendance(conn, session_id: int, student_id: int,
                      ora_ingresso: Optional[str],
                      ora_uscita_pranzo: Optional[str],
                      ora_rientro_pranzo: Optional[str],
                      ora_uscita: Optional[str],
                      assente: bool) -> None:
    conn.execute(
        """INSERT INTO attendance
           (session_id, student_id, ora_ingresso, ora_uscita_pranzo,
            ora_rientro_pranzo, ora_uscita, assente)
           VALUES (?,?,?,?,?,?,?)
           ON CONFLICT(session_id, student_id) DO UPDATE SET
             ora_ingresso=excluded.ora_ingresso,
             ora_uscita_pranzo=excluded.ora_uscita_pranzo,
             ora_rientro_pranzo=excluded.ora_rientro_pranzo,
             ora_uscita=excluded.ora_uscita,
             assente=excluded.assente""",
        (session_id, student_id, ora_ingresso, ora_uscita_pranzo,
         ora_rientro_pranzo, ora_uscita, int(assente))
    )
    conn.commit()


def get_attendance(conn, session_id: int) -> list:
    return [dict(r) for r in conn.execute(
        "SELECT * FROM attendance WHERE session_id=?", (session_id,)
    )]


def get_all_attendance_for_class(conn, class_id: int) -> list:
    """Ritorna tutti i record attendance per una classe, con dati sessione inclusi."""
    return [dict(r) for r in conn.execute(
        """SELECT a.*, s.data, s.ora_inizio, s.ora_uscita_pranzo as s_uscita_pranzo,
                  s.ora_rientro_pranzo as s_rientro_pranzo, s.ora_fine
           FROM attendance a
           JOIN sessions s ON s.id = a.session_id
           WHERE s.class_id = ?
           ORDER BY s.data, a.student_id""",
        (class_id,)
    )]
```

- [x] **Step 4: Esegui test — deve passare**

```bash
pytest tests/test_models.py -v
```

Expected: tutti `PASSED`.

- [x] **Step 5: Commit**

```bash
git add presenze_master/models.py tests/test_models.py
git commit -m "feat: CRUD models for classes, students, sessions, attendance"
```

---

## Task 4: Logic — calcolo ore e report

**Files:**
- Create: `presenze_master/logic.py`
- Create: `tests/test_logic.py`

- [x] **Step 1: Scrivi test logica**

```python
# tests/test_logic.py
from presenze_master.logic import calcola_ore_sessione, calcola_report_studente


def test_ore_presenza_completa():
    sess = {"ora_inizio": "09:00", "ora_uscita_pranzo": "13:00",
            "ora_rientro_pranzo": "14:00", "ora_fine": "18:00"}
    att = {"assente": 0, "ora_ingresso": None, "ora_uscita_pranzo": None,
           "ora_rientro_pranzo": None, "ora_uscita": None}
    assert calcola_ore_sessione(att, sess) == 8.0


def test_ore_ingresso_posticipato():
    sess = {"ora_inizio": "09:00", "ora_uscita_pranzo": "13:00",
            "ora_rientro_pranzo": "14:00", "ora_fine": "18:00"}
    att = {"assente": 0, "ora_ingresso": "10:00", "ora_uscita_pranzo": None,
           "ora_rientro_pranzo": None, "ora_uscita": None}
    assert calcola_ore_sessione(att, sess) == 7.0


def test_ore_uscita_anticipata():
    sess = {"ora_inizio": "09:00", "ora_uscita_pranzo": "13:00",
            "ora_rientro_pranzo": "14:00", "ora_fine": "18:00"}
    att = {"assente": 0, "ora_ingresso": None, "ora_uscita_pranzo": None,
           "ora_rientro_pranzo": None, "ora_uscita": "17:00"}
    assert calcola_ore_sessione(att, sess) == 7.0


def test_ore_assente():
    sess = {"ora_inizio": "09:00", "ora_uscita_pranzo": "13:00",
            "ora_rientro_pranzo": "14:00", "ora_fine": "18:00"}
    att = {"assente": 1, "ora_ingresso": None, "ora_uscita_pranzo": None,
           "ora_rientro_pranzo": None, "ora_uscita": None}
    assert calcola_ore_sessione(att, sess) == 0.0


def test_report_studente_promosso():
    # 3 sessioni da 8 ore ciascuna = 24 ore su 24 monte ore → 100% → promosso
    sessioni = [
        {"ora_inizio": "09:00", "ora_uscita_pranzo": "13:00",
         "ora_rientro_pranzo": "14:00", "ora_fine": "18:00"}
    ] * 3
    presenze = [
        {"assente": 0, "ora_ingresso": None, "ora_uscita_pranzo": None,
         "ora_rientro_pranzo": None, "ora_uscita": None}
    ] * 3
    result = calcola_report_studente(sessioni, presenze, monte_ore=24, soglia=80.0)
    assert result["ore_fatte"] == 24.0
    assert result["percentuale"] == 100.0
    assert result["promosso"] is True


def test_report_studente_non_promosso():
    # 1 sessione fatta su 3 necessarie = 8/24 = 33% < 80%
    sessioni = [
        {"ora_inizio": "09:00", "ora_uscita_pranzo": "13:00",
         "ora_rientro_pranzo": "14:00", "ora_fine": "18:00"}
    ] * 3
    presenze = [
        {"assente": 0, "ora_ingresso": None, "ora_uscita_pranzo": None,
         "ora_rientro_pranzo": None, "ora_uscita": None},
        {"assente": 1, "ora_ingresso": None, "ora_uscita_pranzo": None,
         "ora_rientro_pranzo": None, "ora_uscita": None},
        {"assente": 1, "ora_ingresso": None, "ora_uscita_pranzo": None,
         "ora_rientro_pranzo": None, "ora_uscita": None},
    ]
    result = calcola_report_studente(sessioni, presenze, monte_ore=24, soglia=80.0)
    assert result["ore_fatte"] == 8.0
    assert round(result["percentuale"], 1) == 33.3
    assert result["promosso"] is False
```

- [x] **Step 2: Esegui test — deve fallire**

```bash
pytest tests/test_logic.py -v
```

Expected: `FAILED` — ImportError.

- [x] **Step 3: Implementa logic.py**

```python
from datetime import datetime
from typing import Optional


def _parse(t: Optional[str]) -> Optional[datetime]:
    if t is None:
        return None
    return datetime.strptime(t, "%H:%M")


def _hours(a: datetime, b: datetime) -> float:
    return (b - a).total_seconds() / 3600


def calcola_ore_sessione(att: dict, sess: dict) -> float:
    """
    att: record attendance (assente, ora_ingresso, ora_uscita_pranzo,
                            ora_rientro_pranzo, ora_uscita)
    sess: record session  (ora_inizio, ora_uscita_pranzo, ora_rientro_pranzo, ora_fine)
    """
    if att["assente"]:
        return 0.0

    ingresso      = _parse(att["ora_ingresso"])      or _parse(sess["ora_inizio"])
    usc_pranzo    = _parse(att["ora_uscita_pranzo"])  or _parse(sess["ora_uscita_pranzo"])
    rien_pranzo   = _parse(att["ora_rientro_pranzo"]) or _parse(sess["ora_rientro_pranzo"])
    uscita        = _parse(att["ora_uscita"])         or _parse(sess["ora_fine"])

    return _hours(ingresso, usc_pranzo) + _hours(rien_pranzo, uscita)


def calcola_report_studente(sessioni: list, presenze: list,
                             monte_ore: float, soglia: float) -> dict:
    """
    sessioni: lista di dict sessione (stesso ordine di presenze)
    presenze: lista di dict attendance (stesso ordine di sessioni)
              se uno studente è assente senza record, passa dict con assente=1
    """
    ore_fatte = sum(
        calcola_ore_sessione(att, sess)
        for att, sess in zip(presenze, sessioni)
    )
    percentuale = (ore_fatte / monte_ore * 100) if monte_ore > 0 else 0.0
    return {
        "ore_fatte": ore_fatte,
        "monte_ore": monte_ore,
        "percentuale": round(percentuale, 2),
        "promosso": percentuale >= soglia,
    }
```

- [x] **Step 4: Esegui test — deve passare**

```bash
pytest tests/test_logic.py -v
```

Expected: tutti `PASSED`.

- [x] **Step 5: Commit**

```bash
git add presenze_master/logic.py tests/test_logic.py
git commit -m "feat: business logic for hours calculation and report"
```

---

## Task 5: Excel — export e import

**Files:**
- Create: `presenze_master/excel.py`
- Create: `tests/test_excel.py`

- [x] **Step 1: Scrivi test export/import round-trip**

```python
# tests/test_excel.py
import tempfile, os
from pathlib import Path
from presenze_master.db import init_db
from presenze_master.models import (
    create_class, create_student, create_session, upsert_attendance
)
from presenze_master.excel import export_all, import_all
import sqlite3


def make_conn():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    init_db(c)
    return c


def test_export_import_roundtrip():
    conn = make_conn()
    cls_id = create_class(conn, "Master AI", 400, 80.0)
    sid = create_student(conn, cls_id, "Mario", "Rossi")
    sess_id = create_session(conn, cls_id, "2026-01-10")
    upsert_attendance(conn, sess_id, sid, "10:00", None, None, None, False)

    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        path = Path(f.name)

    try:
        export_all(conn, path)
        assert path.exists()

        conn2 = make_conn()
        import_all(conn2, path)

        from presenze_master.models import get_classes, get_students, get_sessions, get_attendance
        classes = get_classes(conn2)
        assert len(classes) == 1
        assert classes[0]["nome"] == "Master AI"
        students = get_students(conn2, classes[0]["id"])
        assert len(students) == 1
        assert students[0]["cognome"] == "Rossi"
    finally:
        os.unlink(path)
```

- [x] **Step 2: Esegui test — deve fallire**

```bash
pytest tests/test_excel.py -v
```

Expected: `FAILED` — ImportError.

- [x] **Step 3: Implementa excel.py**

```python
from pathlib import Path
import sqlite3
from openpyxl import Workbook, load_workbook
from presenze_master.models import (
    get_classes, get_students, get_sessions, get_attendance,
    get_all_attendance_for_class, create_class, create_student,
    create_session, upsert_attendance, update_class,
)
from presenze_master.logic import calcola_ore_sessione, calcola_report_studente


def export_all(conn, path: Path) -> None:
    wb = Workbook()
    wb.remove(wb.active)  # rimuovi foglio vuoto default

    classes = get_classes(conn)

    # Foglio indice
    ws_idx = wb.create_sheet("Indice")
    ws_idx.append(["ID", "Nome master", "Monte ore", "Soglia %"])
    for cls in classes:
        ws_idx.append([cls["id"], cls["nome"], cls["monte_ore"], cls["soglia_percentuale"]])

    for cls in classes:
        cls_id = cls["id"]
        safe_name = cls["nome"][:28]  # Excel: max 31 char per sheet name
        students = get_students(conn, cls_id)
        sessions = get_sessions(conn, cls_id)

        # Foglio Studenti
        ws_s = wb.create_sheet(f"{safe_name}_Studenti")
        ws_s.append(["ID", "Cognome", "Nome"])
        for st in students:
            ws_s.append([st["id"], st["cognome"], st["nome"]])

        # Foglio Sessioni
        ws_sess = wb.create_sheet(f"{safe_name}_Sessioni")
        ws_sess.append(["ID", "Data", "Inizio", "Uscita pranzo", "Rientro pranzo", "Fine"])
        for se in sessions:
            ws_sess.append([se["id"], se["data"], se["ora_inizio"],
                            se["ora_uscita_pranzo"], se["ora_rientro_pranzo"], se["ora_fine"]])

        # Foglio Presenze (griglia dettagliata)
        ws_p = wb.create_sheet(f"{safe_name}_Presenze")
        header = ["Cognome", "Nome"]
        for se in sessions:
            header += [f"{se['data']}_ingresso", f"{se['data']}_usc_pranzo",
                       f"{se['data']}_rien_pranzo", f"{se['data']}_uscita",
                       f"{se['data']}_assente"]
        ws_p.append(header)

        for st in students:
            row = [st["cognome"], st["nome"]]
            for se in sessions:
                att_list = [a for a in get_attendance(conn, se["id"])
                            if a["student_id"] == st["id"]]
                if att_list:
                    a = att_list[0]
                    row += [a["ora_ingresso"], a["ora_uscita_pranzo"],
                            a["ora_rientro_pranzo"], a["ora_uscita"], a["assente"]]
                else:
                    row += [None, None, None, None, 0]
            ws_p.append(row)

        # Foglio Report
        ws_r = wb.create_sheet(f"{safe_name}_Report")
        ws_r.append(["Cognome", "Nome", "Ore fatte", "Monte ore", "% presenza", "Esito"])
        for st in students:
            presenze = []
            for se in sessions:
                att_list = [a for a in get_attendance(conn, se["id"])
                            if a["student_id"] == st["id"]]
                if att_list:
                    presenze.append(att_list[0])
                else:
                    presenze.append({"assente": 1, "ora_ingresso": None,
                                     "ora_uscita_pranzo": None, "ora_rientro_pranzo": None,
                                     "ora_uscita": None})
            rep = calcola_report_studente(sessions, presenze,
                                          cls["monte_ore"], cls["soglia_percentuale"])
            esito = "Promosso" if rep["promosso"] else "Non promosso"
            ws_r.append([st["cognome"], st["nome"], rep["ore_fatte"],
                         rep["monte_ore"], rep["percentuale"], esito])

    wb.save(path)


def import_all(conn, path: Path) -> None:
    wb = load_workbook(path)

    if "Indice" not in wb.sheetnames:
        raise ValueError("File non valido: foglio 'Indice' mancante")

    ws_idx = wb["Indice"]
    rows = list(ws_idx.iter_rows(min_row=2, values_only=True))

    for row in rows:
        _, nome, monte_ore, soglia = row
        existing = [c for c in get_classes(conn) if c["nome"] == nome]
        if existing:
            cls_id = existing[0]["id"]
            update_class(conn, cls_id, nome, monte_ore, soglia)
        else:
            cls_id = create_class(conn, nome, monte_ore, soglia)

        safe_name = nome[:28]
        snames = wb.sheetnames
        ws_studenti = wb[f"{safe_name}_Studenti"] if f"{safe_name}_Studenti" in snames else None
        ws_sessioni = wb[f"{safe_name}_Sessioni"] if f"{safe_name}_Sessioni" in snames else None
        ws_presenze = wb[f"{safe_name}_Presenze"] if f"{safe_name}_Presenze" in snames else None

        if ws_studenti is None or ws_sessioni is None:
            continue

        # Import studenti — mappa cognome+nome → id
        student_map = {}
        for st_row in ws_studenti.iter_rows(min_row=2, values_only=True):
            _, cognome, nome_st = st_row
            existing_st = [s for s in get_students(conn, cls_id)
                           if s["cognome"] == cognome and s["nome"] == nome_st]
            if existing_st:
                sid = existing_st[0]["id"]
            else:
                sid = create_student(conn, cls_id, nome_st, cognome)
            student_map[(cognome, nome_st)] = sid

        # Import sessioni — mappa data → id
        session_map = {}
        for se_row in ws_sessioni.iter_rows(min_row=2, values_only=True):
            _, data, inizio, usc_p, rien_p, fine = se_row
            existing_se = [s for s in get_sessions(conn, cls_id) if s["data"] == data]
            if existing_se:
                sess_id = existing_se[0]["id"]
            else:
                sess_id = create_session(conn, cls_id, data,
                                         inizio or "09:00", usc_p or "13:00",
                                         rien_p or "14:00", fine or "18:00")
            session_map[data] = sess_id

        # Import presenze
        if ws_presenze is None:
            continue
        header = [c.value for c in ws_presenze[1]]
        sessions_ordered = get_sessions(conn, cls_id)

        for p_row in ws_presenze.iter_rows(min_row=2, values_only=True):
            cognome, nome_st = p_row[0], p_row[1]
            sid = student_map.get((cognome, nome_st))
            if sid is None:
                continue
            col = 2
            for se in sessions_ordered:
                if col + 4 > len(p_row):
                    break
                ingresso, usc_p, rien_p, uscita, assente = p_row[col:col+5]
                upsert_attendance(conn, se["id"], sid, ingresso, usc_p,
                                  rien_p, uscita, bool(assente))
                col += 5
```

- [x] **Step 4: Esegui test — deve passare**

```bash
pytest tests/test_excel.py -v
```

Expected: `PASSED`.

- [x] **Step 5: Commit**

```bash
git add presenze_master/excel.py tests/test_excel.py
git commit -m "feat: Excel export and import"
```

---

## Task 6: GUI — finestra principale e sidebar

**Files:**
- Create: `presenze_master/main.py`
- Create: `presenze_master/gui/app.py`

- [x] **Step 1: Implementa main.py**

```python
# presenze_master/main.py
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
```

- [x] **Step 2: Implementa gui/app.py**

```python
# presenze_master/gui/app.py
import customtkinter as ctk
from tkinter import messagebox, filedialog
from presenze_master.models import (
    get_classes, create_class, update_class, delete_class
)
from presenze_master.excel import export_all, import_all
from pathlib import Path


class App(ctk.CTk):
    def __init__(self, conn):
        super().__init__()
        self.conn = conn
        self.title("Gestione Presenze Master")
        self.geometry("1100x680")
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self._build_layout()
        self._refresh_classes()

    def _build_layout(self):
        # Header
        header = ctk.CTkFrame(self, height=44)
        header.pack(fill="x", padx=8, pady=(8, 0))

        ctk.CTkLabel(header, text="Gestione Presenze Master",
                     font=ctk.CTkFont(size=16, weight="bold")).pack(side="left", padx=12)

        ctk.CTkButton(header, text="Importa", width=100,
                      command=self._import).pack(side="right", padx=6, pady=6)
        ctk.CTkButton(header, text="Esporta tutto", width=120,
                      command=self._export_all).pack(side="right", padx=0, pady=6)

        # Body
        body = ctk.CTkFrame(self)
        body.pack(fill="both", expand=True, padx=8, pady=8)

        # Sidebar
        self.sidebar = ctk.CTkFrame(body, width=220)
        self.sidebar.pack(side="left", fill="y", padx=(0, 8))
        self.sidebar.pack_propagate(False)

        ctk.CTkLabel(self.sidebar, text="Master",
                     font=ctk.CTkFont(weight="bold")).pack(pady=(12, 4))

        self.class_listbox = ctk.CTkScrollableFrame(self.sidebar)
        self.class_listbox.pack(fill="both", expand=True, padx=4)

        btn_frame = ctk.CTkFrame(self.sidebar)
        btn_frame.pack(fill="x", padx=4, pady=8)
        ctk.CTkButton(btn_frame, text="+ Nuovo", command=self._new_class).pack(fill="x", pady=2)
        ctk.CTkButton(btn_frame, text="Rinomina", command=self._rename_class).pack(fill="x", pady=2)
        ctk.CTkButton(btn_frame, text="Elimina", fg_color="#c0392b",
                      command=self._delete_class).pack(fill="x", pady=2)

        # Main area
        self.main_area = ctk.CTkFrame(body)
        self.main_area.pack(side="left", fill="both", expand=True)

        self.no_class_label = ctk.CTkLabel(
            self.main_area, text="Seleziona o crea un master",
            font=ctk.CTkFont(size=14))
        self.no_class_label.pack(expand=True)

        self.tabview = None
        self.selected_class = None
        self._class_buttons = {}

    def _refresh_classes(self):
        for w in self.class_listbox.winfo_children():
            w.destroy()
        self._class_buttons = {}
        classes = get_classes(self.conn)
        for cls in classes:
            btn = ctk.CTkButton(
                self.class_listbox,
                text=cls["nome"],
                anchor="w",
                fg_color="transparent",
                hover_color=("#3a7ebf", "#1f538d"),
                command=lambda c=cls: self._select_class(c)
            )
            btn.pack(fill="x", pady=2)
            self._class_buttons[cls["id"]] = btn

        if self.selected_class:
            existing = [c for c in classes if c["id"] == self.selected_class["id"]]
            if existing:
                self._select_class(existing[0])
            else:
                self.selected_class = None
                self._show_no_class()

    def _show_no_class(self):
        if self.tabview:
            self.tabview.destroy()
            self.tabview = None
        self.no_class_label.pack(expand=True)

    def _select_class(self, cls):
        self.selected_class = cls
        self.no_class_label.pack_forget()
        if self.tabview:
            self.tabview.destroy()

        self.tabview = ctk.CTkTabview(self.main_area)
        self.tabview.pack(fill="both", expand=True)

        from presenze_master.gui.tab_studenti import TabStudenti
        from presenze_master.gui.tab_sessioni import TabStudenti as TabSessTemp
        from presenze_master.gui.tab_sessioni import TabSessioni
        from presenze_master.gui.tab_presenze import TabPresenze
        from presenze_master.gui.tab_report import TabReport

        for name in ["Studenti", "Sessioni", "Presenze", "Report"]:
            self.tabview.add(name)

        TabStudenti(self.tabview.tab("Studenti"), self.conn, cls).pack(fill="both", expand=True)
        TabSessioni(self.tabview.tab("Sessioni"), self.conn, cls).pack(fill="both", expand=True)
        TabPresenze(self.tabview.tab("Presenze"), self.conn, cls).pack(fill="both", expand=True)
        TabReport(self.tabview.tab("Report"), self.conn, cls).pack(fill="both", expand=True)

    def _new_class(self):
        from presenze_master.gui.dialogs import ClassDialog
        dlg = ClassDialog(self, title="Nuovo master")
        if dlg.result:
            create_class(self.conn, dlg.result["nome"],
                         dlg.result["monte_ore"], dlg.result["soglia"])
            self._refresh_classes()

    def _rename_class(self):
        if not self.selected_class:
            messagebox.showinfo("Info", "Seleziona prima un master.")
            return
        from presenze_master.gui.dialogs import ClassDialog
        dlg = ClassDialog(self, title="Modifica master",
                          defaults=self.selected_class)
        if dlg.result:
            update_class(self.conn, self.selected_class["id"],
                         dlg.result["nome"], dlg.result["monte_ore"], dlg.result["soglia"])
            self._refresh_classes()

    def _delete_class(self):
        if not self.selected_class:
            return
        if messagebox.askyesno("Conferma", f"Eliminare '{self.selected_class['nome']}'?\nTutti i dati saranno persi."):
            delete_class(self.conn, self.selected_class["id"])
            self.selected_class = None
            self._refresh_classes()

    def _export_all(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            title="Salva backup"
        )
        if path:
            export_all(self.conn, Path(path))
            messagebox.showinfo("OK", "Export completato.")

    def _import(self):
        path = filedialog.askopenfilename(
            filetypes=[("Excel", "*.xlsx")],
            title="Importa backup"
        )
        if path:
            import_all(self.conn, Path(path))
            messagebox.showinfo("OK", "Import completato.")
            self._refresh_classes()
```

- [x] **Step 3: Avvia app per verifica manuale**

```bash
python -m presenze_master.main
```

Expected: finestra si apre, sidebar vuota, pulsanti Nuovo/Rinomina/Elimina/Esporta/Importa visibili.

- [x] **Step 4: Commit**

```bash
git add presenze_master/main.py presenze_master/gui/app.py
git commit -m "feat: main window and class sidebar"
```

---

## Task 7: GUI — dialogs

**Files:**
- Create: `presenze_master/gui/dialogs.py`

- [x] **Step 1: Implementa dialogs.py**

```python
# presenze_master/gui/dialogs.py
import customtkinter as ctk
from tkinter import simpledialog


class ClassDialog(ctk.CTkToplevel):
    """Dialog per creare/modificare un master."""

    def __init__(self, parent, title="Master", defaults=None):
        super().__init__(parent)
        self.title(title)
        self.geometry("340x220")
        self.resizable(False, False)
        self.grab_set()
        self.result = None

        defaults = defaults or {}

        ctk.CTkLabel(self, text="Nome master:").pack(pady=(16, 2))
        self.nome_var = ctk.StringVar(value=defaults.get("nome", ""))
        ctk.CTkEntry(self, textvariable=self.nome_var, width=280).pack()

        ctk.CTkLabel(self, text="Monte ore totali:").pack(pady=(10, 2))
        self.ore_var = ctk.StringVar(value=str(defaults.get("monte_ore", 400)))
        ctk.CTkEntry(self, textvariable=self.ore_var, width=280).pack()

        ctk.CTkLabel(self, text="Soglia % (es. 80):").pack(pady=(10, 2))
        self.soglia_var = ctk.StringVar(value=str(defaults.get("soglia_percentuale", 80)))
        ctk.CTkEntry(self, textvariable=self.soglia_var, width=280).pack()

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=14)
        ctk.CTkButton(btn_frame, text="Annulla", width=100,
                      command=self.destroy).pack(side="left", padx=6)
        ctk.CTkButton(btn_frame, text="Salva", width=100,
                      command=self._save).pack(side="left", padx=6)

        self.wait_window()

    def _save(self):
        try:
            self.result = {
                "nome": self.nome_var.get().strip(),
                "monte_ore": float(self.ore_var.get()),
                "soglia": float(self.soglia_var.get()),
            }
            if not self.result["nome"]:
                raise ValueError
        except ValueError:
            from tkinter import messagebox
            messagebox.showerror("Errore", "Dati non validi.", parent=self)
            return
        self.destroy()


class StudentDialog(ctk.CTkToplevel):
    """Dialog per aggiungere uno studente."""

    def __init__(self, parent):
        super().__init__(parent)
        self.title("Nuovo studente")
        self.geometry("300x180")
        self.resizable(False, False)
        self.grab_set()
        self.result = None

        ctk.CTkLabel(self, text="Cognome:").pack(pady=(16, 2))
        self.cognome_var = ctk.StringVar()
        ctk.CTkEntry(self, textvariable=self.cognome_var, width=240).pack()

        ctk.CTkLabel(self, text="Nome:").pack(pady=(8, 2))
        self.nome_var = ctk.StringVar()
        ctk.CTkEntry(self, textvariable=self.nome_var, width=240).pack()

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=12)
        ctk.CTkButton(btn_frame, text="Annulla", width=90,
                      command=self.destroy).pack(side="left", padx=6)
        ctk.CTkButton(btn_frame, text="Aggiungi", width=90,
                      command=self._save).pack(side="left", padx=6)

        self.wait_window()

    def _save(self):
        cognome = self.cognome_var.get().strip()
        nome = self.nome_var.get().strip()
        if not cognome or not nome:
            from tkinter import messagebox
            messagebox.showerror("Errore", "Cognome e nome obbligatori.", parent=self)
            return
        self.result = {"cognome": cognome, "nome": nome}
        self.destroy()


class SessionDialog(ctk.CTkToplevel):
    """Dialog per aggiungere/modificare una sessione."""

    def __init__(self, parent, defaults=None):
        super().__init__(parent)
        self.title("Sessione")
        self.geometry("320x280")
        self.resizable(False, False)
        self.grab_set()
        self.result = None
        d = defaults or {}

        fields = [
            ("Data (AAAA-MM-GG):", "data", d.get("data", "")),
            ("Ora inizio:", "ora_inizio", d.get("ora_inizio", "09:00")),
            ("Uscita pranzo:", "ora_uscita_pranzo", d.get("ora_uscita_pranzo", "13:00")),
            ("Rientro pranzo:", "ora_rientro_pranzo", d.get("ora_rientro_pranzo", "14:00")),
            ("Ora fine:", "ora_fine", d.get("ora_fine", "18:00")),
        ]
        self._vars = {}
        for label, key, val in fields:
            ctk.CTkLabel(self, text=label).pack(pady=(6, 0))
            var = ctk.StringVar(value=val)
            ctk.CTkEntry(self, textvariable=var, width=260).pack()
            self._vars[key] = var

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=12)
        ctk.CTkButton(btn_frame, text="Annulla", width=90,
                      command=self.destroy).pack(side="left", padx=6)
        ctk.CTkButton(btn_frame, text="Salva", width=90,
                      command=self._save).pack(side="left", padx=6)

        self.wait_window()

    def _save(self):
        import re
        data = self._vars["data"].get().strip()
        if not re.match(r"\d{4}-\d{2}-\d{2}", data):
            from tkinter import messagebox
            messagebox.showerror("Errore", "Data non valida (usa AAAA-MM-GG).", parent=self)
            return
        self.result = {k: v.get().strip() for k, v in self._vars.items()}
        self.destroy()
```

- [x] **Step 2: Verifica manuale**

```bash
python -m presenze_master.main
```

Crea un master → dialog si apre, si compila, si salva. Master appare in sidebar.

- [x] **Step 3: Commit**

```bash
git add presenze_master/gui/dialogs.py
git commit -m "feat: dialogs for class, student, session"
```

---

## Task 8: GUI — Tab Studenti

**Files:**
- Create: `presenze_master/gui/tab_studenti.py`

- [x] **Step 1: Implementa tab_studenti.py**

```python
# presenze_master/gui/tab_studenti.py
import customtkinter as ctk
from tkinter import messagebox
from presenze_master.models import get_students, create_student, delete_student


class TabStudenti(ctk.CTkFrame):
    def __init__(self, parent, conn, cls):
        super().__init__(parent, fg_color="transparent")
        self.conn = conn
        self.cls = cls
        self._build()
        self._refresh()

    def _build(self):
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=8, pady=8)
        ctk.CTkButton(btn_row, text="+ Aggiungi studente",
                      command=self._add).pack(side="left")
        ctk.CTkButton(btn_row, text="Rimuovi selezionato",
                      fg_color="#c0392b",
                      command=self._remove).pack(side="left", padx=8)

        cols = ("cognome", "nome")
        header = ctk.CTkFrame(self)
        header.pack(fill="x", padx=8)
        for col, text in [("cognome", "Cognome"), ("nome", "Nome")]:
            ctk.CTkLabel(header, text=text, font=ctk.CTkFont(weight="bold"),
                         width=200, anchor="w").pack(side="left", padx=4)

        self.scroll = ctk.CTkScrollableFrame(self)
        self.scroll.pack(fill="both", expand=True, padx=8, pady=4)
        self._rows = []
        self._selected_id = None

    def _refresh(self):
        for w in self.scroll.winfo_children():
            w.destroy()
        self._rows = []
        self._selected_id = None
        students = get_students(self.conn, self.cls["id"])
        for st in students:
            row_frame = ctk.CTkFrame(self.scroll, cursor="hand2")
            row_frame.pack(fill="x", pady=1)
            ctk.CTkLabel(row_frame, text=st["cognome"], width=200, anchor="w").pack(side="left", padx=4)
            ctk.CTkLabel(row_frame, text=st["nome"], width=200, anchor="w").pack(side="left", padx=4)
            sid = st["id"]
            row_frame.bind("<Button-1>", lambda e, f=row_frame, i=sid: self._select(f, i))
            for child in row_frame.winfo_children():
                child.bind("<Button-1>", lambda e, f=row_frame, i=sid: self._select(f, i))
            self._rows.append((row_frame, sid))

    def _select(self, frame, student_id):
        for f, _ in self._rows:
            f.configure(fg_color="transparent")
        frame.configure(fg_color=("#3a7ebf", "#1f538d"))
        self._selected_id = student_id

    def _add(self):
        from presenze_master.gui.dialogs import StudentDialog
        dlg = StudentDialog(self)
        if dlg.result:
            create_student(self.conn, self.cls["id"],
                           dlg.result["nome"], dlg.result["cognome"])
            self._refresh()

    def _remove(self):
        if not self._selected_id:
            messagebox.showinfo("Info", "Seleziona uno studente.")
            return
        if messagebox.askyesno("Conferma", "Rimuovere lo studente? Le presenze associate saranno eliminate."):
            delete_student(self.conn, self._selected_id)
            self._refresh()
```

- [x] **Step 2: Verifica manuale**

```bash
python -m presenze_master.main
```

Crea master → tab Studenti → aggiungi 2-3 studenti → rimuovine uno.

- [x] **Step 3: Commit**

```bash
git add presenze_master/gui/tab_studenti.py
git commit -m "feat: tab studenti"
```

---

## Task 9: GUI — Tab Sessioni

**Files:**
- Create: `presenze_master/gui/tab_sessioni.py`

- [x] **Step 1: Implementa tab_sessioni.py**

```python
# presenze_master/gui/tab_sessioni.py
import customtkinter as ctk
from tkinter import messagebox
from presenze_master.models import get_sessions, create_session, delete_session, update_session


class TabSessioni(ctk.CTkFrame):
    def __init__(self, parent, conn, cls):
        super().__init__(parent, fg_color="transparent")
        self.conn = conn
        self.cls = cls
        self._selected_id = None
        self._rows = []
        self._build()
        self._refresh()

    def _build(self):
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=8, pady=8)
        ctk.CTkButton(btn_row, text="+ Aggiungi sessione",
                      command=self._add).pack(side="left")
        ctk.CTkButton(btn_row, text="Modifica", command=self._edit).pack(side="left", padx=8)
        ctk.CTkButton(btn_row, text="Rimuovi", fg_color="#c0392b",
                      command=self._remove).pack(side="left")

        header = ctk.CTkFrame(self)
        header.pack(fill="x", padx=8)
        for text, w in [("Data", 120), ("Inizio", 80), ("Usc. pranzo", 100),
                        ("Rien. pranzo", 100), ("Fine", 80)]:
            ctk.CTkLabel(header, text=text, font=ctk.CTkFont(weight="bold"),
                         width=w, anchor="w").pack(side="left", padx=4)

        self.scroll = ctk.CTkScrollableFrame(self)
        self.scroll.pack(fill="both", expand=True, padx=8, pady=4)

    def _refresh(self):
        for w in self.scroll.winfo_children():
            w.destroy()
        self._rows = []
        self._selected_id = None
        sessions = get_sessions(self.conn, self.cls["id"])
        for se in sessions:
            row_frame = ctk.CTkFrame(self.scroll, cursor="hand2")
            row_frame.pack(fill="x", pady=1)
            for val, w in [(se["data"], 120), (se["ora_inizio"], 80),
                           (se["ora_uscita_pranzo"], 100), (se["ora_rientro_pranzo"], 100),
                           (se["ora_fine"], 80)]:
                ctk.CTkLabel(row_frame, text=val, width=w, anchor="w").pack(side="left", padx=4)
            sid = se["id"]
            row_frame.bind("<Button-1>", lambda e, f=row_frame, i=sid: self._select(f, i))
            for child in row_frame.winfo_children():
                child.bind("<Button-1>", lambda e, f=row_frame, i=sid: self._select(f, i))
            self._rows.append((row_frame, sid, se))

    def _select(self, frame, session_id):
        for f, _, _ in self._rows:
            f.configure(fg_color="transparent")
        frame.configure(fg_color=("#3a7ebf", "#1f538d"))
        self._selected_id = session_id

    def _get_selected_session(self):
        for _, sid, se in self._rows:
            if sid == self._selected_id:
                return se
        return None

    def _add(self):
        from presenze_master.gui.dialogs import SessionDialog
        dlg = SessionDialog(self)
        if dlg.result:
            create_session(self.conn, self.cls["id"],
                           dlg.result["data"], dlg.result["ora_inizio"],
                           dlg.result["ora_uscita_pranzo"], dlg.result["ora_rientro_pranzo"],
                           dlg.result["ora_fine"])
            self._refresh()

    def _edit(self):
        se = self._get_selected_session()
        if not se:
            messagebox.showinfo("Info", "Seleziona una sessione.")
            return
        from presenze_master.gui.dialogs import SessionDialog
        dlg = SessionDialog(self, defaults=se)
        if dlg.result:
            update_session(self.conn, se["id"],
                           dlg.result["data"], dlg.result["ora_inizio"],
                           dlg.result["ora_uscita_pranzo"], dlg.result["ora_rientro_pranzo"],
                           dlg.result["ora_fine"])
            self._refresh()

    def _remove(self):
        if not self._selected_id:
            messagebox.showinfo("Info", "Seleziona una sessione.")
            return
        if messagebox.askyesno("Conferma", "Rimuovere la sessione? Le presenze associate saranno eliminate."):
            delete_session(self.conn, self._selected_id)
            self._refresh()
```

- [x] **Step 2: Verifica manuale**

```bash
python -m presenze_master.main
```

Tab Sessioni: aggiungi 2 sessioni, modifica orari, rimuovi una.

- [x] **Step 3: Commit**

```bash
git add presenze_master/gui/tab_sessioni.py
git commit -m "feat: tab sessioni"
```

---

## Task 10: GUI — Tab Presenze

**Files:**
- Create: `presenze_master/gui/tab_presenze.py`

- [x] **Step 1: Implementa tab_presenze.py**

```python
# presenze_master/gui/tab_presenze.py
import customtkinter as ctk
from tkinter import messagebox
from presenze_master.models import (
    get_sessions, get_students, get_attendance, upsert_attendance
)


class TabPresenze(ctk.CTkFrame):
    def __init__(self, parent, conn, cls):
        super().__init__(parent, fg_color="transparent")
        self.conn = conn
        self.cls = cls
        self._session_id = None
        self._build()

    def _build(self):
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=8, pady=8)
        ctk.CTkLabel(top, text="Sessione:").pack(side="left")
        self.session_var = ctk.StringVar()
        self.session_combo = ctk.CTkComboBox(
            top, variable=self.session_var, width=220,
            command=self._on_session_change
        )
        self.session_combo.pack(side="left", padx=8)
        ctk.CTkButton(top, text="Salva", command=self._save).pack(side="left")

        self.scroll = ctk.CTkScrollableFrame(self)
        self.scroll.pack(fill="both", expand=True, padx=8, pady=4)

        self._session_map = {}
        self._rows = {}
        self._refresh_sessions()

    def _refresh_sessions(self):
        sessions = get_sessions(self.conn, self.cls["id"])
        self._session_map = {se["data"]: se["id"] for se in sessions}
        values = [se["data"] for se in sessions]
        self.session_combo.configure(values=values)
        if values:
            self.session_var.set(values[0])
            self._load_grid(self._session_map[values[0]])

    def _on_session_change(self, value):
        sess_id = self._session_map.get(value)
        if sess_id:
            self._load_grid(sess_id)

    def _load_grid(self, session_id):
        self._session_id = session_id
        for w in self.scroll.winfo_children():
            w.destroy()
        self._rows = {}

        sessions = get_sessions(self.conn, self.cls["id"])
        sess = next((s for s in sessions if s["id"] == session_id), None)
        if not sess:
            return

        # Header riga
        header = ctk.CTkFrame(self.scroll)
        header.pack(fill="x", pady=(0, 4))
        for text, w in [("Cognome", 140), ("Nome", 120), ("Ingresso", 90),
                        ("Usc. pranzo", 90), ("Rien. pranzo", 90),
                        ("Uscita", 90), ("Assente", 70)]:
            ctk.CTkLabel(header, text=text, font=ctk.CTkFont(weight="bold"),
                         width=w, anchor="w").pack(side="left", padx=2)

        att_list = get_attendance(self.conn, session_id)
        att_map = {a["student_id"]: a for a in att_list}
        students = get_students(self.conn, self.cls["id"])

        for st in students:
            att = att_map.get(st["id"])
            row = ctk.CTkFrame(self.scroll)
            row.pack(fill="x", pady=1)

            ctk.CTkLabel(row, text=st["cognome"], width=140, anchor="w").pack(side="left", padx=2)
            ctk.CTkLabel(row, text=st["nome"], width=120, anchor="w").pack(side="left", padx=2)

            vars_ = {}
            for key, default_key, w in [
                ("ora_ingresso", "ora_inizio", 90),
                ("ora_uscita_pranzo", "ora_uscita_pranzo", 90),
                ("ora_rientro_pranzo", "ora_rientro_pranzo", 90),
                ("ora_uscita", "ora_fine", 90),
            ]:
                val = (att[key] if att and att[key] else "") if att else ""
                var = ctk.StringVar(value=val)
                entry = ctk.CTkEntry(row, textvariable=var, width=w,
                                     placeholder_text=sess[default_key])
                entry.pack(side="left", padx=2)
                vars_[key] = var

            assente_var = ctk.IntVar(value=(att["assente"] if att else 0))
            cb = ctk.CTkCheckBox(row, text="", variable=assente_var, width=70,
                                 command=lambda av=assente_var, rv=vars_: self._toggle_assente(av, rv))
            cb.pack(side="left", padx=2)
            vars_["assente"] = assente_var

            self._toggle_assente(assente_var, vars_)
            self._rows[st["id"]] = vars_

    def _toggle_assente(self, assente_var, row_vars):
        # Disabilita/abilita entry orari in base al flag assente
        # (CustomTkinter non ha stato disabled su Entry via variabile, usiamo state)
        pass  # Lo stato visivo è gestito dall'utente; il salvataggio usa il flag

    def _save(self):
        if not self._session_id:
            return
        for student_id, vars_ in self._rows.items():
            def _v(var):
                s = var.get().strip()
                return s if s else None

            upsert_attendance(
                self.conn,
                session_id=self._session_id,
                student_id=student_id,
                ora_ingresso=_v(vars_["ora_ingresso"]),
                ora_uscita_pranzo=_v(vars_["ora_uscita_pranzo"]),
                ora_rientro_pranzo=_v(vars_["ora_rientro_pranzo"]),
                ora_uscita=_v(vars_["ora_uscita"]),
                assente=bool(vars_["assente"].get())
            )
        messagebox.showinfo("OK", "Presenze salvate.")
```

- [x] **Step 2: Verifica manuale**

```bash
python -m presenze_master.main
```

Con master, studenti e sessioni già creati: vai su tab Presenze → seleziona sessione → modifica orari → Salva → riapri → dati persistono.

- [x] **Step 3: Commit**

```bash
git add presenze_master/gui/tab_presenze.py
git commit -m "feat: tab presenze con griglia orari"
```

---

## Task 11: GUI — Tab Report

**Files:**
- Create: `presenze_master/gui/tab_report.py`

- [x] **Step 1: Implementa tab_report.py**

```python
# presenze_master/gui/tab_report.py
import customtkinter as ctk
from tkinter import filedialog, messagebox
from pathlib import Path
from presenze_master.models import get_students, get_sessions, get_attendance
from presenze_master.logic import calcola_report_studente
from presenze_master.excel import export_all


class TabReport(ctk.CTkFrame):
    def __init__(self, parent, conn, cls):
        super().__init__(parent, fg_color="transparent")
        self.conn = conn
        self.cls = cls
        self._build()
        self._refresh()

    def _build(self):
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=8, pady=8)
        ctk.CTkButton(btn_row, text="Aggiorna", command=self._refresh).pack(side="left")
        ctk.CTkButton(btn_row, text="Esporta Report Excel",
                      command=self._export).pack(side="left", padx=8)

        header = ctk.CTkFrame(self)
        header.pack(fill="x", padx=8)
        for text, w in [("Cognome", 160), ("Nome", 140), ("Ore fatte", 90),
                        ("Monte ore", 90), ("% presenza", 90), ("Esito", 120)]:
            ctk.CTkLabel(header, text=text, font=ctk.CTkFont(weight="bold"),
                         width=w, anchor="w").pack(side="left", padx=4)

        self.scroll = ctk.CTkScrollableFrame(self)
        self.scroll.pack(fill="both", expand=True, padx=8, pady=4)

    def _refresh(self):
        for w in self.scroll.winfo_children():
            w.destroy()

        students = get_students(self.conn, self.cls["id"])
        sessions = get_sessions(self.conn, self.cls["id"])

        for st in students:
            presenze = []
            for se in sessions:
                att_list = [a for a in get_attendance(self.conn, se["id"])
                            if a["student_id"] == st["id"]]
                if att_list:
                    presenze.append(att_list[0])
                else:
                    presenze.append({"assente": 1, "ora_ingresso": None,
                                     "ora_uscita_pranzo": None, "ora_rientro_pranzo": None,
                                     "ora_uscita": None})

            rep = calcola_report_studente(sessions, presenze,
                                          self.cls["monte_ore"],
                                          self.cls["soglia_percentuale"])

            row = ctk.CTkFrame(self.scroll)
            row.pack(fill="x", pady=1)

            esito_color = "#27ae60" if rep["promosso"] else "#c0392b"
            esito_text = "✓ Promosso" if rep["promosso"] else "✗ Non promosso"

            for val, w in [(st["cognome"], 160), (st["nome"], 140),
                           (f"{rep['ore_fatte']:.1f}", 90),
                           (f"{rep['monte_ore']:.0f}", 90),
                           (f"{rep['percentuale']:.1f}%", 90)]:
                ctk.CTkLabel(row, text=val, width=w, anchor="w").pack(side="left", padx=4)

            ctk.CTkLabel(row, text=esito_text, width=120, anchor="w",
                         text_color=esito_color).pack(side="left", padx=4)

    def _export(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            title="Salva report"
        )
        if path:
            export_all(self.conn, Path(path))
            messagebox.showinfo("OK", f"Report esportato in:\n{path}")
```

- [x] **Step 2: Verifica manuale**

```bash
python -m presenze_master.main
```

Tab Report: dopo aver inserito presenze, visualizza ore, % ed esito corretto. Esporta → file Excel aperto con i fogli corretti.

- [x] **Step 3: Commit**

```bash
git add presenze_master/gui/tab_report.py
git commit -m "feat: tab report con calcolo ore e export Excel"
```

---

## Task 12: Fix import in app.py

**Files:**
- Modify: `presenze_master/gui/app.py`

L'`app.py` nel Task 6 contiene un'importazione errata (`from presenze_master.gui.tab_sessioni import TabStudenti as TabSessTemp`). Va rimossa.

- [x] **Step 1: Correggi l'import in app.py**

Trova il metodo `_select_class` in `presenze_master/gui/app.py` e sostituisci il blocco import con:

```python
        from presenze_master.gui.tab_studenti import TabStudenti
        from presenze_master.gui.tab_sessioni import TabSessioni
        from presenze_master.gui.tab_presenze import TabPresenze
        from presenze_master.gui.tab_report import TabReport
```

- [x] **Step 2: Verifica**

```bash
python -m presenze_master.main
```

Nessun errore all'avvio. Tutte e 4 le tab si aprono selezionando un master.

- [x] **Step 3: Esegui tutti i test**

```bash
pytest tests/ -v
```

Expected: tutti `PASSED`.

- [x] **Step 4: Commit**

```bash
git add presenze_master/gui/app.py
git commit -m "fix: correct import in app.py _select_class"
```

---

## Task 13: Packaging — PyInstaller .exe

**Files:**
- Create: `presenze_master.spec`
- Create: `build.bat`

- [x] **Step 1: Crea presenze_master.spec**

```python
# presenze_master.spec
block_cipher = None

a = Analysis(
    ['presenze_master/main.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=['customtkinter', 'openpyxl'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='PresenzeMaster',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
```

- [x] **Step 2: Crea build.bat**

```bat
@echo off
pyinstaller presenze_master.spec --clean
echo.
echo Build completata. Exe in: dist\PresenzeMaster.exe
pause
```

- [x] **Step 3: Build**

```bash
pyinstaller presenze_master.spec --clean
```

Expected: `dist/PresenzeМaster.exe` creato (~25MB).

- [x] **Step 4: Verifica exe**

Doppio clic su `dist/PresenzeМaster.exe`. App si apre, crea `presenze_master.db` nella cartella `dist/`.

- [x] **Step 5: Commit**

```bash
git add presenze_master.spec build.bat
git commit -m "chore: PyInstaller spec and build script"
```

---

## Task 14: Test finale integrazione

- [x] **Step 1: Esegui suite completa**

```bash
pytest tests/ -v
```

Expected: tutti `PASSED` — test_models, test_logic, test_excel.

- [x] **Step 2: Smoke test manuale**

1. Avvia `python -m presenze_master.main`
2. Crea master "Test Master" con 24 ore, soglia 80%
3. Aggiungi 3 studenti
4. Aggiungi 3 sessioni (date diverse, orari default)
5. Tab Presenze: per sessione 1, segna studente A come assente, modifica ingresso studente B a 10:00
6. Tab Report: verifica ore e % corretti per ogni studente
7. Esporta tutto → apri Excel → verifica fogli
8. Crea nuovo DB (cancella .db) → Importa → verifica dati ripristinati

- [x] **Step 3: Commit finale**

```bash
git add -A
git commit -m "feat: complete attendance management app"
```

---

## Modifiche post-piano (implementate dopo la stesura del piano)

### Campo `matricola` negli studenti
- Aggiunto campo `matricola TEXT DEFAULT ''` alla tabella `students`
- `create_student` e `update_student` accettano parametro `matricola`
- Tab Studenti mostra colonna matricola
- Tab Presenze mostra colonna matricola, ordinabile
- Excel: colonna Matricola in tutti i fogli (`_Studenti`, `_Presenze`, `_Report`)

### Cambio semantica `calcola_ore_sessione`
Il piano originale usava fallback ai default sessione per campi NULL:
```python
# piano originale
ore = (uscita_pranzo - ingresso) + (uscita - rientro_pranzo)
# con fallback: ingresso = att.ora_ingresso ?? sess.ora_inizio, ecc.
```
Implementazione finale: nessun fallback. Ingresso/uscita NULL → 0h (assente implicito):
```python
# implementazione attuale
if ingresso is None or uscita is None: return 0.0
ore = (uscita − ingresso) − (rien_p − usc_p) se entrambi presenti
```

### `valida_coerenza_orari` (nuovo in `logic.py`)
Funzione di validazione che verifica ordine temporale e presenza simmetrica dei campi pausa pranzo. Chiamata da `tab_presenze._save()` prima di scrivere sul DB.

### `update_student` (nuovo in `models.py`)
CRUD completo per studenti: `update_student(conn, student_id, nome, cognome, matricola)`.

### Miglioramenti Tab Presenze
- Pre-fill default sessione per nuovi record (nessun attendance salvata)
- Dirty flag: avviso se si cambia sessione con modifiche non salvate
- Ordinamento colonne (cognome/nome/matricola) cliccando l'header
- Checkbox Assente disabilita i campi orario via `entry.configure(state="disabled")`
- Auto-assente: tutti i campi vuoti al salvataggio → `assente=True` automatico
- Validazione HH:MM con `re.fullmatch` prima di scrivere sul DB
