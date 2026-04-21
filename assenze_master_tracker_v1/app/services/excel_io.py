"""Export e import Excel per un master.

Il file Excel prodotto contiene 5 fogli:
  - Master     : una sola riga con i dati del master
  - Alunni     : una riga per alunno
  - Lezioni    : una riga per lezione
  - Presenze   : una riga per presenza (formato normalizzato)
  - Timesheet  : layout classico, 4 righe per alunno + 1 totale, una colonna per data

L'import rilegge Master/Alunni/Lezioni/Presenze e sovrascrive il master selezionato.
"""
from __future__ import annotations

from datetime import datetime, date, time, timedelta
from io import BytesIO

import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from ..models import db, Master, Alunno, Lezione, Presenza
from .ore import ore_giornaliere, presenza_vuota, riepilogo_alunno


HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(color="FFFFFF", bold=True)
TOTAL_FILL = PatternFill("solid", fgColor="D9E1F2")
THIN_BORDER = Border(
    left=Side(style="thin", color="CCCCCC"),
    right=Side(style="thin", color="CCCCCC"),
    top=Side(style="thin", color="CCCCCC"),
    bottom=Side(style="thin", color="CCCCCC"),
)


def _style_header_row(ws, row: int, n_cols: int) -> None:
    for c in range(1, n_cols + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")


def export_master(master: Master) -> bytes:
    """Esporta il master in un workbook Excel e restituisce i byte."""
    wb = Workbook()
    # rimuove il foglio default
    default = wb.active
    wb.remove(default)

    _write_sheet_master(wb, master)
    _write_sheet_alunni(wb, master)
    _write_sheet_lezioni(wb, master)
    _write_sheet_presenze(wb, master)
    _write_sheet_timesheet(wb, master)

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _write_sheet_master(wb: Workbook, master: Master) -> None:
    ws = wb.create_sheet("Master")
    headers = ["id", "nome", "descrizione", "monte_ore", "created_at"]
    for i, h in enumerate(headers, 1):
        ws.cell(row=1, column=i, value=h)
    _style_header_row(ws, 1, len(headers))
    ws.cell(row=2, column=1, value=master.id)
    ws.cell(row=2, column=2, value=master.nome)
    ws.cell(row=2, column=3, value=master.descrizione or "")
    ws.cell(row=2, column=4, value=master.monte_ore)
    ws.cell(row=2, column=5, value=master.created_at.isoformat() if master.created_at else "")
    ws.column_dimensions["A"].width = 6
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 40
    ws.column_dimensions["D"].width = 12
    ws.column_dimensions["E"].width = 22


def _write_sheet_alunni(wb: Workbook, master: Master) -> None:
    ws = wb.create_sheet("Alunni")
    headers = ["id", "nome", "cognome", "email", "matricola"]
    for i, h in enumerate(headers, 1):
        ws.cell(row=1, column=i, value=h)
    _style_header_row(ws, 1, len(headers))
    for r, a in enumerate(master.alunni, start=2):
        ws.cell(row=r, column=1, value=a.id)
        ws.cell(row=r, column=2, value=a.nome)
        ws.cell(row=r, column=3, value=a.cognome)
        ws.cell(row=r, column=4, value=a.email or "")
        ws.cell(row=r, column=5, value=a.matricola or "")
    for i, w in enumerate([6, 20, 20, 30, 15], 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def _write_sheet_lezioni(wb: Workbook, master: Master) -> None:
    ws = wb.create_sheet("Lezioni")
    headers = ["id", "data", "ora_inizio", "ora_fine", "note"]
    for i, h in enumerate(headers, 1):
        ws.cell(row=1, column=i, value=h)
    _style_header_row(ws, 1, len(headers))
    for r, l in enumerate(master.lezioni, start=2):
        ws.cell(row=r, column=1, value=l.id)
        ws.cell(row=r, column=2, value=l.data.isoformat() if l.data else "")
        ws.cell(row=r, column=3, value=l.ora_inizio.strftime("%H:%M") if l.ora_inizio else "")
        ws.cell(row=r, column=4, value=l.ora_fine.strftime("%H:%M") if l.ora_fine else "")
        ws.cell(row=r, column=5, value=l.note or "")
    for i, w in enumerate([6, 12, 12, 12, 30], 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def _write_sheet_presenze(wb: Workbook, master: Master) -> None:
    ws = wb.create_sheet("Presenze")
    headers = ["alunno_id", "lezione_id", "data", "alunno",
               "ingresso_am", "uscita_am", "ingresso_pm", "uscita_pm", "note"]
    for i, h in enumerate(headers, 1):
        ws.cell(row=1, column=i, value=h)
    _style_header_row(ws, 1, len(headers))
    r = 2
    for lez in master.lezioni:
        for p in lez.presenze:
            ws.cell(row=r, column=1, value=p.alunno_id)
            ws.cell(row=r, column=2, value=p.lezione_id)
            ws.cell(row=r, column=3, value=lez.data.isoformat() if lez.data else "")
            ws.cell(row=r, column=4, value=p.alunno.nome_completo)
            ws.cell(row=r, column=5, value=p.ingresso_am.strftime("%H:%M") if p.ingresso_am else "")
            ws.cell(row=r, column=6, value=p.uscita_am.strftime("%H:%M") if p.uscita_am else "")
            ws.cell(row=r, column=7, value=p.ingresso_pm.strftime("%H:%M") if p.ingresso_pm else "")
            ws.cell(row=r, column=8, value=p.uscita_pm.strftime("%H:%M") if p.uscita_pm else "")
            ws.cell(row=r, column=9, value=p.note or "")
            r += 1
    for i, w in enumerate([10, 10, 12, 25, 12, 12, 12, 12, 25], 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def _write_sheet_timesheet(wb: Workbook, master: Master) -> None:
    """Layout classico: colonne = date, 4 righe per alunno + 1 riga totale."""
    ws = wb.create_sheet("Timesheet")
    # Header
    ws.cell(row=1, column=1, value="Discenti")
    ws.cell(row=1, column=2, value="Orario")
    for i, lez in enumerate(master.lezioni):
        c = 3 + i
        ws.cell(row=1, column=c, value=lez.data)
        ws.cell(row=1, column=c).number_format = "dd/mm/yyyy"
    col_tot = 3 + len(master.lezioni)
    ws.cell(row=1, column=col_tot, value="Totale ore")
    ws.cell(row=1, column=col_tot + 1, value="Assenze")
    ws.cell(row=1, column=col_tot + 2, value="Monte ore")
    n_cols = col_tot + 2
    _style_header_row(ws, 1, n_cols)

    # Ogni alunno: 4 righe (timestamp) + 1 riga totale
    labels = ["Ingresso", "Uscita", "Ingresso", "Uscita"]
    presenze_by_key = {}
    for lez in master.lezioni:
        for p in lez.presenze:
            presenze_by_key[(p.alunno_id, p.lezione_id)] = p

    row = 2
    for alunno in master.alunni:
        start_row = row
        # nome merged sulle 4 righe
        ws.cell(row=row, column=1, value=alunno.nome_completo)
        ws.merge_cells(start_row=row, start_column=1, end_row=row + 3, end_column=1)
        ws.cell(row=row, column=1).alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        attr_by_index = ["ingresso_am", "uscita_am", "ingresso_pm", "uscita_pm"]
        for k in range(4):
            ws.cell(row=row + k, column=2, value=labels[k])
            ws.cell(row=row + k, column=2).alignment = Alignment(horizontal="center")
            for i, lez in enumerate(master.lezioni):
                c = 3 + i
                p = presenze_by_key.get((alunno.id, lez.id))
                t = getattr(p, attr_by_index[k]) if p else None
                if t:
                    ws.cell(row=row + k, column=c, value=t.strftime("%H:%M"))
                    ws.cell(row=row + k, column=c).alignment = Alignment(horizontal="center")

        # Riga totale giornaliero
        total_row = row + 4
        ws.cell(row=total_row, column=1, value="Totale Ore")
        ws.cell(row=total_row, column=1).fill = TOTAL_FILL
        ws.cell(row=total_row, column=1).font = Font(italic=True)
        for i, lez in enumerate(master.lezioni):
            c = 3 + i
            p = presenze_by_key.get((alunno.id, lez.id))
            ore = ore_giornaliere(p)
            if ore > 0:
                ws.cell(row=total_row, column=c, value=_fmt_ore(ore))
            ws.cell(row=total_row, column=c).fill = TOTAL_FILL
            ws.cell(row=total_row, column=c).alignment = Alignment(horizontal="center")

        # Totali riga per alunno
        rie = riepilogo_alunno(alunno, master)
        ws.cell(row=total_row, column=col_tot, value=_fmt_ore(rie["ore_totali"]))
        ws.cell(row=total_row, column=col_tot + 1, value=rie["assenze"])
        ws.cell(row=total_row, column=col_tot + 2, value=_fmt_ore(master.monte_ore))
        for cc in (col_tot, col_tot + 1, col_tot + 2):
            ws.cell(row=total_row, column=cc).fill = TOTAL_FILL
            ws.cell(row=total_row, column=cc).alignment = Alignment(horizontal="center")

        row = total_row + 1

    # Dimensioni colonne
    ws.column_dimensions["A"].width = 25
    ws.column_dimensions["B"].width = 12
    for i in range(len(master.lezioni)):
        ws.column_dimensions[get_column_letter(3 + i)].width = 11
    ws.column_dimensions[get_column_letter(col_tot)].width = 12
    ws.column_dimensions[get_column_letter(col_tot + 1)].width = 10
    ws.column_dimensions[get_column_letter(col_tot + 2)].width = 12
    ws.freeze_panes = "C2"


def _fmt_ore(valore: float) -> str:
    if valore is None:
        return ""
    ore_int = int(valore)
    minuti = int(round((float(valore) - ore_int) * 60))
    if minuti == 60:
        ore_int += 1
        minuti = 0
    return f"{ore_int:02d}:{minuti:02d}"


# -------------- IMPORT --------------

def import_master(file_stream, target_master: Master | None = None) -> Master:
    """Importa un file xlsx. Se target_master è fornito, ne sovrascrive i dati.
    Altrimenti crea un nuovo master."""
    wb = openpyxl.load_workbook(file_stream, data_only=True)

    required = {"Master", "Alunni", "Lezioni", "Presenze"}
    missing = required - set(wb.sheetnames)
    if missing:
        raise ValueError(
            f"Fogli mancanti nel file: {', '.join(sorted(missing))}. "
            f"Usa un file esportato dall'app."
        )

    ws_master = wb["Master"]
    ws_alunni = wb["Alunni"]
    ws_lezioni = wb["Lezioni"]
    ws_presenze = wb["Presenze"]

    # Riga 2 del foglio Master
    m_nome = ws_master.cell(row=2, column=2).value or "Master importato"
    m_desc = ws_master.cell(row=2, column=3).value or ""
    m_ore = float(ws_master.cell(row=2, column=4).value or 0.0)

    if target_master is None:
        master = Master(nome=m_nome, descrizione=m_desc, monte_ore=m_ore)
        db.session.add(master)
        db.session.flush()
    else:
        master = target_master
        master.nome = m_nome
        master.descrizione = m_desc
        master.monte_ore = m_ore
        # Elimino alunni e lezioni esistenti (cascade elimina anche le presenze)
        for a in list(master.alunni):
            db.session.delete(a)
        for l in list(master.lezioni):
            db.session.delete(l)
        db.session.flush()

    # Map di id vecchi -> nuovi oggetti
    alunni_by_old_id: dict[int, Alunno] = {}
    for row in ws_alunni.iter_rows(min_row=2, values_only=True):
        if not row or row[1] is None:
            continue
        old_id = _as_int(row[0])
        a = Alunno(
            master_id=master.id,
            nome=str(row[1] or "").strip(),
            cognome=str(row[2] or "").strip(),
            email=(str(row[3]).strip() if row[3] else None) or None,
            matricola=(str(row[4]).strip() if row[4] else None) or None,
        )
        db.session.add(a)
        db.session.flush()
        if old_id is not None:
            alunni_by_old_id[old_id] = a

    lezioni_by_old_id: dict[int, Lezione] = {}
    for row in ws_lezioni.iter_rows(min_row=2, values_only=True):
        if not row or row[1] is None:
            continue
        old_id = _as_int(row[0])
        d = _as_date(row[1])
        if d is None:
            continue
        l = Lezione(
            master_id=master.id,
            data=d,
            ora_inizio=_as_time(row[2]),
            ora_fine=_as_time(row[3]),
            note=str(row[4] or "").strip(),
        )
        db.session.add(l)
        db.session.flush()
        if old_id is not None:
            lezioni_by_old_id[old_id] = l

    # Presenze: richiedono alunno_id e lezione_id
    for row in ws_presenze.iter_rows(min_row=2, values_only=True):
        if not row:
            continue
        old_alunno = _as_int(row[0])
        old_lezione = _as_int(row[1])
        if old_alunno is None or old_lezione is None:
            continue
        al = alunni_by_old_id.get(old_alunno)
        le = lezioni_by_old_id.get(old_lezione)
        if al is None or le is None:
            continue
        p = Presenza(
            alunno_id=al.id,
            lezione_id=le.id,
            ingresso_am=_as_time(row[4]),
            uscita_am=_as_time(row[5]),
            ingresso_pm=_as_time(row[6]),
            uscita_pm=_as_time(row[7]),
            note=str(row[8] or "").strip() if len(row) > 8 else "",
        )
        db.session.add(p)

    db.session.commit()
    return master


def _as_int(v) -> int | None:
    try:
        if v is None or v == "":
            return None
        return int(v)
    except (ValueError, TypeError):
        return None


def _as_date(v) -> date | None:
    if v is None or v == "":
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    s = str(v).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def _as_time(v) -> time | None:
    if v is None or v == "":
        return None
    if isinstance(v, time):
        return v
    if isinstance(v, datetime):
        return v.time()
    if isinstance(v, timedelta):
        total = int(v.total_seconds())
        return time((total // 3600) % 24, (total % 3600) // 60)
    s = str(v).strip()
    for fmt in ("%H:%M:%S", "%H:%M"):
        try:
            return datetime.strptime(s, fmt).time()
        except ValueError:
            continue
    return None
