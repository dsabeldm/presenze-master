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
