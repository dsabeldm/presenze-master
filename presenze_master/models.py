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


def create_student(conn, class_id: int, nome: str, cognome: str, matricola: str = "") -> int:
    cur = conn.execute(
        "INSERT INTO students (class_id, nome, cognome, matricola) VALUES (?,?,?,?)",
        (class_id, nome, cognome, matricola)
    )
    conn.commit()
    return cur.lastrowid


def get_students(conn, class_id: int) -> list:
    return [dict(r) for r in conn.execute(
        "SELECT * FROM students WHERE class_id=? ORDER BY cognome, nome",
        (class_id,)
    )]


def update_student(conn, student_id: int, nome: str, cognome: str, matricola: str = "") -> None:
    conn.execute(
        "UPDATE students SET nome=?, cognome=?, matricola=? WHERE id=?",
        (nome, cognome, matricola, student_id)
    )
    conn.commit()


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
