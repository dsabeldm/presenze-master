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
