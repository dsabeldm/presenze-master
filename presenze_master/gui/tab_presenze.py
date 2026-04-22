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
        self._dirty = False
        self._build()

    def _build(self):
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=8, pady=8)
        ctk.CTkLabel(top, text="Sessione:").pack(side="left")
        self.session_var = ctk.StringVar()
        self.session_combo = ctk.CTkComboBox(
            top, variable=self.session_var, width=220,
            command=self._on_session_change, state="readonly"
        )
        self.session_combo.pack(side="left", padx=8)
        ctk.CTkButton(top, text="Salva", command=self._save).pack(side="left")
        self.hint_label = ctk.CTkLabel(top, text="Formato orari: HH:MM (es. 09:00)",
                                        text_color="#888")
        self.hint_label.pack(side="left", padx=12)

        self.scroll = ctk.CTkScrollableFrame(self)
        self.scroll.pack(fill="both", expand=True, padx=8, pady=4)

        self._session_map = {}
        self._rows = {}
        self._row_entries = {}   # student_id → lista di CTkEntry per (dis)abilitare
        self._refresh_sessions()

    def _refresh_sessions(self):
        sessions = get_sessions(self.conn, self.cls["id"])
        self._session_map = {se["data"]: se["id"] for se in sessions}
        values = [se["data"] for se in sessions]
        self.session_combo.configure(values=values)
        if values:
            current = self.session_var.get()
            if current not in values:
                self.session_var.set(values[0])
                self._load_grid(self._session_map[values[0]])
            else:
                # Ricarica comunque per rispecchiare eventuali nuovi studenti
                self._load_grid(self._session_map[current])
        else:
            self.session_var.set("")
            self._session_id = None
            for w in self.scroll.winfo_children():
                w.destroy()
            self._rows = {}

    def _on_session_change(self, value):
        if self._dirty:
            if not messagebox.askyesno(
                "Modifiche non salvate",
                "Ci sono modifiche non salvate. Cambiare sessione comunque?\n"
                "Le modifiche andranno perse."
            ):
                # Ripristina selezione precedente
                for data, sid in self._session_map.items():
                    if sid == self._session_id:
                        self.session_var.set(data)
                        return
                return
        sess_id = self._session_map.get(value)
        if sess_id:
            self._load_grid(sess_id)

    def _load_grid(self, session_id):
        self._session_id = session_id
        self._dirty = False
        for w in self.scroll.winfo_children():
            w.destroy()
        self._rows = {}
        self._row_entries = {}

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

        if not students:
            lbl = ctk.CTkLabel(self.scroll,
                               text="Nessuno studente. Aggiungili dal tab 'Studenti'.",
                               text_color="#888")
            lbl.pack(pady=20)
            return

        for st in students:
            att = att_map.get(st["id"])
            row = ctk.CTkFrame(self.scroll)
            row.pack(fill="x", pady=1)

            ctk.CTkLabel(row, text=st["cognome"], width=140, anchor="w").pack(side="left", padx=2)
            ctk.CTkLabel(row, text=st["nome"], width=120, anchor="w").pack(side="left", padx=2)

            vars_ = {}
            entries = []
            for key, default_key, w in [
                ("ora_ingresso", "ora_inizio", 90),
                ("ora_uscita_pranzo", "ora_uscita_pranzo", 90),
                ("ora_rientro_pranzo", "ora_rientro_pranzo", 90),
                ("ora_uscita", "ora_fine", 90),
            ]:
                val = (att[key] if att and att[key] else "") if att else ""
                var = ctk.StringVar(value=val)
                var.trace_add("write", lambda *a: self._mark_dirty())
                entry = ctk.CTkEntry(row, textvariable=var, width=w,
                                     placeholder_text=sess[default_key])
                entry.pack(side="left", padx=2)
                vars_[key] = var
                entries.append(entry)

            assente_var = ctk.IntVar(value=(att["assente"] if att else 0))
            cb = ctk.CTkCheckBox(
                row, text="", variable=assente_var, width=70,
                command=lambda sid=st["id"]: (self._mark_dirty(), self._toggle_assente(sid))
            )
            cb.pack(side="left", padx=2)
            vars_["assente"] = assente_var

            self._rows[st["id"]] = vars_
            self._row_entries[st["id"]] = entries
            # Applica stato iniziale
            self._toggle_assente(st["id"])

    def _mark_dirty(self):
        self._dirty = True

    def _toggle_assente(self, student_id):
        """Disabilita/abilita campi orari in base al flag assente."""
        vars_ = self._rows.get(student_id)
        entries = self._row_entries.get(student_id, [])
        if not vars_:
            return
        is_assente = bool(vars_["assente"].get())
        state = "disabled" if is_assente else "normal"
        for entry in entries:
            try:
                entry.configure(state=state)
            except Exception:
                pass

    @staticmethod
    def _parse_time(s):
        """Ritorna stringa HH:MM se valida, None se vuota, alza ValueError se formato errato."""
        import re
        from datetime import datetime
        s = s.strip()
        if not s:
            return None
        if not re.fullmatch(r"\d{2}:\d{2}", s):
            raise ValueError(f"Formato ora non valido: '{s}' (usa HH:MM, es. 09:00)")
        try:
            datetime.strptime(s, "%H:%M")
        except ValueError:
            raise ValueError(f"Orario non esistente: '{s}'")
        return s

    def _save(self):
        if not self._session_id:
            messagebox.showwarning("Attenzione", "Nessuna sessione selezionata.")
            return
        if not self._rows:
            messagebox.showinfo("Info", "Nessuno studente da salvare.")
            return
        try:
            rows_data = []
            for student_id, vars_ in self._rows.items():
                is_assente = bool(vars_["assente"].get())
                if is_assente:
                    rows_data.append((student_id, {
                        "ora_ingresso": None, "ora_uscita_pranzo": None,
                        "ora_rientro_pranzo": None, "ora_uscita": None,
                        "assente": True,
                    }))
                else:
                    rows_data.append((student_id, {
                        "ora_ingresso":       self._parse_time(vars_["ora_ingresso"].get()),
                        "ora_uscita_pranzo":  self._parse_time(vars_["ora_uscita_pranzo"].get()),
                        "ora_rientro_pranzo": self._parse_time(vars_["ora_rientro_pranzo"].get()),
                        "ora_uscita":         self._parse_time(vars_["ora_uscita"].get()),
                        "assente": False,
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
            self._dirty = False
            messagebox.showinfo("OK", "Presenze salvate.")
        except ValueError as e:
            messagebox.showerror("Formato non valido", str(e))
        except Exception as e:
            messagebox.showerror("Errore", f"Salvataggio fallito:\n{e}")
