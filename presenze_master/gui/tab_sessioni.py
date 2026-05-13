import customtkinter as ctk
from tkinter import messagebox
from presenze_master.models import get_sessions, create_session, delete_session, update_session


class TabSessioni(ctk.CTkFrame):
    def __init__(self, parent, conn, cls):
        super().__init__(parent, fg_color="transparent")
        self.conn = conn
        self.cls = cls
        self._selected_id = None
        self._rows = []
        self._sort_asc = True
        self._data_lbl = None
        self._build()
        self._refresh()

    def _build(self):
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=8, pady=8)
        ctk.CTkButton(btn_row, text="+ Aggiungi sessione",
                      command=self._add).pack(side="left")
        ctk.CTkButton(btn_row, text="Modifica", command=self._edit).pack(side="left", padx=8)
        ctk.CTkButton(btn_row, text="Rimuovi", fg_color="#c0392b",
                      command=self._remove).pack(side="left")

        header = ctk.CTkFrame(self)
        header.pack(fill="x", padx=8)

        self._data_lbl = ctk.CTkLabel(
            header, text="Data ▲",
            font=ctk.CTkFont(weight="bold"), width=120, anchor="w", cursor="hand2"
        )
        self._data_lbl.pack(side="left", padx=4)
        self._data_lbl.bind("<Button-1>", lambda e: self._sort_by_data())

        for text, w in [("Inizio", 80), ("Usc. pranzo", 100), ("Rien. pranzo", 100), ("Fine", 80)]:
            ctk.CTkLabel(header, text=text, font=ctk.CTkFont(weight="bold"),
                         width=w, anchor="w").pack(side="left", padx=4)

        self.scroll = ctk.CTkScrollableFrame(self)
        self.scroll.pack(fill="both", expand=True, padx=8, pady=4)

    def _sort_by_data(self):
        self._sort_asc = not self._sort_asc
        self._data_lbl.configure(text="Data ▲" if self._sort_asc else "Data ▼")
        self._refresh()

    def _refresh(self):
        for w in self.scroll.winfo_children():
            w.destroy()
        self._rows = []
        self._selected_id = None
        sessions = get_sessions(self.conn, self.cls["id"])
        sessions.sort(key=lambda s: s["data"], reverse=not self._sort_asc)
        for se in sessions:
            row_frame = ctk.CTkFrame(self.scroll, cursor="hand2")
            row_frame.pack(fill="x", pady=1)
            for val, w in [(se["data"], 120), (se["ora_inizio"], 80),
                           (se["ora_uscita_pranzo"], 100), (se["ora_rientro_pranzo"], 100),
                           (se["ora_fine"], 80)]:
                ctk.CTkLabel(row_frame, text=val, width=w, anchor="w").pack(side="left", padx=4)
            sid = se["id"]
            row_frame.bind("<Button-1>", lambda e, f=row_frame, i=sid: self._select(f, i))
            for child in row_frame.winfo_children():
                child.bind("<Button-1>", lambda e, f=row_frame, i=sid: self._select(f, i))
            self._rows.append((row_frame, sid, se))

    def _select(self, frame, session_id):
        for f, _, _ in self._rows:
            f.configure(fg_color="transparent")
        frame.configure(fg_color=("#3a7ebf", "#1f538d"))
        self._selected_id = session_id

    def _get_selected_session(self):
        for _, sid, se in self._rows:
            if sid == self._selected_id:
                return se
        return None

    def _add(self):
        from presenze_master.gui.dialogs import SessionDialog
        dlg = SessionDialog(self)
        if dlg.result:
            create_session(self.conn, self.cls["id"],
                           dlg.result["data"], dlg.result["ora_inizio"],
                           dlg.result["ora_uscita_pranzo"], dlg.result["ora_rientro_pranzo"],
                           dlg.result["ora_fine"])
            self._refresh()

    def _edit(self):
        se = self._get_selected_session()
        if not se:
            messagebox.showinfo("Info", "Seleziona una sessione.")
            return
        from presenze_master.gui.dialogs import SessionDialog
        dlg = SessionDialog(self, defaults=se)
        if dlg.result:
            update_session(self.conn, se["id"],
                           dlg.result["data"], dlg.result["ora_inizio"],
                           dlg.result["ora_uscita_pranzo"], dlg.result["ora_rientro_pranzo"],
                           dlg.result["ora_fine"])
            self._refresh()

    def _remove(self):
        if not self._selected_id:
            messagebox.showinfo("Info", "Seleziona una sessione.")
            return
        if messagebox.askyesno("Conferma", "Rimuovere la sessione? Le presenze associate saranno eliminate."):
            delete_session(self.conn, self._selected_id)
            self._refresh()
