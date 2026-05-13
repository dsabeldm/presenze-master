import customtkinter as ctk
from tkinter import filedialog, messagebox
from pathlib import Path
from presenze_master.models import (
    get_students, get_sessions, get_all_attendance_for_class
)
from presenze_master.logic import calcola_report_studente
from presenze_master.excel import export_all


class TabReport(ctk.CTkFrame):
    def __init__(self, parent, conn, cls):
        super().__init__(parent, fg_color="transparent")
        self.conn = conn
        self.cls = cls
        self._sort_col = "cognome"
        self._sort_asc = True
        self._header_labels = {}
        self._build()
        self._refresh()

    def _build(self):
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=8, pady=8)
        ctk.CTkButton(btn_row, text="Aggiorna", command=self._refresh).pack(side="left")
        ctk.CTkButton(btn_row, text="Esporta Report Excel",
                      command=self._export).pack(side="left", padx=8)

        self.summary_label = ctk.CTkLabel(btn_row, text="",
                                          font=ctk.CTkFont(weight="bold"))
        self.summary_label.pack(side="right", padx=8)

        header = ctk.CTkFrame(self)
        header.pack(fill="x", padx=8)
        for key, text, w in [("cognome", "Cognome", 160), ("nome", "Nome", 140),
                              ("matricola", "Matricola", 100)]:
            indicator = " ▲" if key == self._sort_col else ""
            lbl = ctk.CTkLabel(header, text=text + indicator,
                               font=ctk.CTkFont(weight="bold"),
                               width=w, anchor="w", cursor="hand2")
            lbl.pack(side="left", padx=4)
            lbl.bind("<Button-1>", lambda e, k=key: self._sort_by(k))
            self._header_labels[key] = (lbl, text)
        for text, w in [("Ore fatte", 90), ("Monte ore", 90), ("% presenza", 90), ("Esito", 120)]:
            ctk.CTkLabel(header, text=text, font=ctk.CTkFont(weight="bold"),
                         width=w, anchor="w").pack(side="left", padx=4)

        self.scroll = ctk.CTkScrollableFrame(self)
        self.scroll.pack(fill="both", expand=True, padx=8, pady=4)

    def _refresh(self):
        for w in self.scroll.winfo_children():
            w.destroy()

        try:
            students = get_students(self.conn, self.cls["id"])
            students.sort(
                key=lambda s: (s.get(self._sort_col) or "").lower(),
                reverse=not self._sort_asc
            )
            sessions = get_sessions(self.conn, self.cls["id"])

            # 1 sola query per tutte le attendance → O(N) invece di O(N×M)
            all_att = get_all_attendance_for_class(self.conn, self.cls["id"])
            att_by_student_session = {}
            for a in all_att:
                att_by_student_session[(a["student_id"], a["session_id"])] = a

            promossi = 0
            for st in students:
                presenze = []
                for se in sessions:
                    att = att_by_student_session.get((st["id"], se["id"]))
                    if att:
                        presenze.append(att)
                    else:
                        presenze.append({"assente": 1, "ora_ingresso": None,
                                         "ora_uscita_pranzo": None, "ora_rientro_pranzo": None,
                                         "ora_uscita": None})

                rep = calcola_report_studente(sessions, presenze,
                                              self.cls["monte_ore"],
                                              self.cls["soglia_percentuale"])

                if rep["promosso"]:
                    promossi += 1

                row = ctk.CTkFrame(self.scroll)
                row.pack(fill="x", pady=1)

                esito_color = "#27ae60" if rep["promosso"] else "#c0392b"
                esito_text = "✓ Promosso" if rep["promosso"] else "✗ Non promosso"

                for val, w in [(st["cognome"], 160), (st["nome"], 140),
                               (st.get("matricola", ""), 100),
                               (f"{rep['ore_fatte']:.1f}", 90),
                               (f"{rep['monte_ore']:.0f}", 90),
                               (f"{rep['percentuale']:.1f}%", 90)]:
                    ctk.CTkLabel(row, text=val, width=w, anchor="w").pack(side="left", padx=4)

                ctk.CTkLabel(row, text=esito_text, width=120, anchor="w",
                             text_color=esito_color).pack(side="left", padx=4)

            total = len(students)
            self.summary_label.configure(
                text=f"Promossi: {promossi}/{total}" if total else ""
            )
        except Exception as e:
            messagebox.showerror("Errore Report", f"Calcolo fallito:\n{e}")

    def _sort_by(self, col):
        if self._sort_col == col:
            self._sort_asc = not self._sort_asc
        else:
            self._sort_col = col
            self._sort_asc = True
        for key, (lbl, text) in self._header_labels.items():
            if key == self._sort_col:
                lbl.configure(text=text + (" ▲" if self._sort_asc else " ▼"))
            else:
                lbl.configure(text=text)
        self._refresh()

    def _export(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            title="Salva report"
        )
        if path:
            try:
                export_all(self.conn, Path(path))
                messagebox.showinfo("OK", f"Report esportato in:\n{path}")
            except Exception as e:
                messagebox.showerror("Errore", f"Export fallito:\n{e}")
