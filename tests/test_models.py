from presenze_master.models import (
    create_class, get_classes, update_class, delete_class,
    create_student, get_students, delete_student,
    create_session, get_sessions, delete_session,
    upsert_attendance, get_attendance,
)

def test_schema_tables(conn):
    tables = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    )}
    assert {"classes", "students", "sessions", "attendance"} <= tables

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
