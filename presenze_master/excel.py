from pathlib import Path
import sqlite3
from datetime import datetime, date, time
from openpyxl import Workbook, load_workbook
from presenze_master.models import (
    get_classes, get_students, get_sessions, get_attendance,
    get_all_attendance_for_class, create_class, create_student,
    create_session, upsert_attendance, update_class,
)
from presenze_master.logic import calcola_ore_sessione, calcola_report_studente


def _norm_date(v):
    """Normalizza valore data da cella Excel a stringa YYYY-MM-DD."""
    if v is None:
        return None
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, date):
        return v.strftime("%Y-%m-%d")
    return str(v).strip()


def _norm_time(v):
    """Normalizza valore orario da cella Excel a stringa HH:MM."""
    if v is None:
        return None
    if isinstance(v, time):
        return v.strftime("%H:%M")
    if isinstance(v, datetime):
        return v.strftime("%H:%M")
    s = str(v).strip()
    return s if s else None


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

        # 1 sola query attendance per classe → index per (student_id, session_id)
        all_att = get_all_attendance_for_class(conn, cls_id)
        att_idx = {(a["student_id"], a["session_id"]): a for a in all_att}

        # Foglio Studenti
        ws_s = wb.create_sheet(f"{safe_name}_Studenti")
        ws_s.append(["ID", "Cognome", "Nome", "Matricola"])
        for st in students:
            ws_s.append([st["id"], st["cognome"], st["nome"], st.get("matricola", "")])

        # Foglio Sessioni
        ws_sess = wb.create_sheet(f"{safe_name}_Sessioni")
        ws_sess.append(["ID", "Data", "Inizio", "Uscita pranzo", "Rientro pranzo", "Fine"])
        for se in sessions:
            ws_sess.append([se["id"], se["data"], se["ora_inizio"],
                            se["ora_uscita_pranzo"], se["ora_rientro_pranzo"], se["ora_fine"]])

        # Foglio Presenze (griglia dettagliata)
        ws_p = wb.create_sheet(f"{safe_name}_Presenze")
        header = ["Cognome", "Nome", "Matricola"]
        for se in sessions:
            header += [f"{se['data']}_ingresso", f"{se['data']}_usc_pranzo",
                       f"{se['data']}_rien_pranzo", f"{se['data']}_uscita",
                       f"{se['data']}_assente"]
        ws_p.append(header)

        for st in students:
            row = [st["cognome"], st["nome"], st.get("matricola", "")]
            for se in sessions:
                a = att_idx.get((st["id"], se["id"]))
                if a:
                    row += [a["ora_ingresso"], a["ora_uscita_pranzo"],
                            a["ora_rientro_pranzo"], a["ora_uscita"], a["assente"]]
                else:
                    row += [None, None, None, None, 0]
            ws_p.append(row)

        # Foglio Report
        ws_r = wb.create_sheet(f"{safe_name}_Report")
        ws_r.append(["Cognome", "Nome", "Matricola", "Ore fatte", "Monte ore", "% presenza", "Esito"])
        for st in students:
            presenze = []
            for se in sessions:
                a = att_idx.get((st["id"], se["id"]))
                if a:
                    presenze.append(a)
                else:
                    presenze.append({"assente": 1, "ora_ingresso": None,
                                     "ora_uscita_pranzo": None, "ora_rientro_pranzo": None,
                                     "ora_uscita": None})
            rep = calcola_report_studente(sessions, presenze,
                                          cls["monte_ore"], cls["soglia_percentuale"])
            esito = "Promosso" if rep["promosso"] else "Non promosso"
            ws_r.append([st["cognome"], st["nome"], st.get("matricola", ""),
                         round(rep["ore_fatte"], 1), rep["monte_ore"], rep["percentuale"], esito])

    wb.save(path)


def import_all(conn, path: Path) -> None:
    wb = load_workbook(path)

    if "Indice" not in wb.sheetnames:
        raise ValueError("File non valido: foglio 'Indice' mancante")

    ws_idx = wb["Indice"]
    rows = list(ws_idx.iter_rows(min_row=2, values_only=True))

    for row in rows:
        if not row or row[1] is None:
            continue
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

        # Carica una volta gli studenti/sessioni esistenti → evita N² query
        existing_students = {(s["cognome"], s["nome"]): s["id"]
                             for s in get_students(conn, cls_id)}
        existing_sessions = {s["data"]: s["id"] for s in get_sessions(conn, cls_id)}

        # Import studenti — mappa cognome+nome → id
        student_map = {}
        for st_row in ws_studenti.iter_rows(min_row=2, values_only=True):
            if not st_row or st_row[1] is None:
                continue
            _, cognome, nome_st = st_row[0], st_row[1], st_row[2]
            matricola = str(st_row[3]).strip() if len(st_row) > 3 and st_row[3] is not None else ""
            key = (cognome, nome_st)
            if key in existing_students:
                sid = existing_students[key]
            else:
                sid = create_student(conn, cls_id, nome_st, cognome, matricola)
                existing_students[key] = sid
            student_map[key] = sid

        # Import sessioni — mappa data → id
        session_map = {}
        for se_row in ws_sessioni.iter_rows(min_row=2, values_only=True):
            if not se_row or se_row[1] is None:
                continue
            _, data, inizio, usc_p, rien_p, fine = se_row
            data = _norm_date(data)
            inizio = _norm_time(inizio) or "09:00"
            usc_p = _norm_time(usc_p) or "13:00"
            rien_p = _norm_time(rien_p) or "14:00"
            fine = _norm_time(fine) or "18:00"
            if data in existing_sessions:
                sess_id = existing_sessions[data]
            else:
                sess_id = create_session(conn, cls_id, data, inizio, usc_p, rien_p, fine)
                existing_sessions[data] = sess_id
            session_map[data] = sess_id

        # Import presenze
        if ws_presenze is None:
            continue
        sessions_ordered = get_sessions(conn, cls_id)

        for p_row in ws_presenze.iter_rows(min_row=2, values_only=True):
            if not p_row or p_row[0] is None:
                continue
            cognome, nome_st = p_row[0], p_row[1]
            sid = student_map.get((cognome, nome_st))
            if sid is None:
                continue
            col = 3  # skip matricola at index 2
            for se in sessions_ordered:
                if col + 4 >= len(p_row):
                    break
                ingresso = _norm_time(p_row[col])
                usc_p = _norm_time(p_row[col + 1])
                rien_p = _norm_time(p_row[col + 2])
                uscita = _norm_time(p_row[col + 3])
                assente = p_row[col + 4]
                upsert_attendance(conn, se["id"], sid, ingresso, usc_p,
                                  rien_p, uscita, bool(assente))
                col += 5
