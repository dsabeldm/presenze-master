# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Run app
python -m presenze_master.main

# Run tests
pytest

# Run single test file
pytest tests/test_logic.py

# Build executable
build.bat
# or
pyinstaller presenze_master.spec --clean
```

Install deps: `pip install -r requirements.txt`

## Architecture

Desktop attendance-tracking app (Python + CustomTkinter + SQLite) for managing student attendance at master-level courses.

### Data model (SQLite, cascading deletes)

- **classes** — course masters (name, total hours, pass threshold %)
- **students** — enrolled per class
- **sessions** — course days with 4 time slots (start, lunch-out, lunch-in, end)
- **attendance** — per-student per-session (entry/exit times + absent flag)

### Module map

| Module | Role |
|--------|------|
| `main.py` | Entry point; resolves DB path for frozen (.exe) vs source |
| `db.py` | SQLite connection, schema init, migrations |
| `models.py` | All CRUD for the 4 tables |
| `logic.py` | **Core business logic**: hour calculation, report aggregation, time-coherence validation |
| `excel.py` | Export all classes to .xlsx (multi-sheet); import from .xlsx |
| `gui/app.py` | Main window: sidebar (class list) + header (export/import) |
| `gui/tab_*.py` | Four tabs: students, sessions, attendance grid, report |
| `gui/dialogs.py` | Modal forms (class CRUD, session editor) |

### Key business rules (in `logic.py`)

- `calcola_ore_sessione()` — hours = (exit − entry) − lunch break, min 0; session split into morning/afternoon segments
- `calcola_report_studente()` — sums hours across sessions, computes % vs threshold → pass/fail
- `valida_coerenza_orari()` — enforces time ordering (entry < lunch-out < lunch-in < exit)
- Absent flag overrides time entries (student gets 0 h for that session)

### GUI data flow

1. Select/create class → loads students + sessions
2. Tabs refresh on switch (models queried fresh each time)
3. Attendance grid: each cell = entry/exit pair or absent checkbox
4. Report tab aggregates via `logic.py` and renders pass/fail per student

### Distribution

PyInstaller bundles to `dist/PresenzeMaster.exe` (windowed, no console). `main.py` uses `sys.frozen` to locate the DB next to the executable.
