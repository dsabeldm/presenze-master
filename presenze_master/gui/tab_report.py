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

        try:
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
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Errore Report", f"Calcolo fallito:\n{e}")

    def _export(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            title="Salva report"
        )
        if path:
            export_all(self.conn, Path(path))
            messagebox.showinfo("OK", f"Report esportato in:\n{path}")
