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

    @staticmethod
    def _parse_time(s):
        """Ritorna stringa HH:MM se valida, None se vuota, alza ValueError se formato errato."""
        import re
        s = s.strip()
        if not s:
            return None
        if not re.match(r"^\d{2}:\d{2}$", s):
            raise ValueError(f"Formato ora non valido: '{s}' (usa HH:MM, es. 09:00)")
        return s

    def _save(self):
        if not self._session_id:
            messagebox.showwarning("Attenzione", "Nessuna sessione selezionata.")
            return
        try:
            rows_data = []
            for student_id, vars_ in self._rows.items():
                rows_data.append((student_id, {
                    "ora_ingresso":       self._parse_time(vars_["ora_ingresso"].get()),
                    "ora_uscita_pranzo":  self._parse_time(vars_["ora_uscita_pranzo"].get()),
                    "ora_rientro_pranzo": self._parse_time(vars_["ora_rientro_pranzo"].get()),
                    "ora_uscita":         self._parse_time(vars_["ora_uscita"].get()),
                    "assente":            bool(vars_["assente"].get()),
                }))

            for student_id, vals in rows_data:
                upsert_attendance(
                    self.conn,
                    session_id=self._session_id,
                    student_id=student_id,
                    ora_ingresso=vals["ora_ingresso"],
                    ora_uscita_pranzo=vals["ora_uscita_pranzo"],
                    ora_rientro_pranzo=vals["ora_rientro_pranzo"],
                    ora_uscita=vals["ora_uscita"],
                    assente=vals["assente"],
                )
            messagebox.showinfo("OK", "Presenze salvate.")
        except ValueError as e:
            messagebox.showerror("Formato non valido", str(e))
        except Exception as e:
            messagebox.showerror("Errore", f"Salvataggio fallito:\n{e}")
