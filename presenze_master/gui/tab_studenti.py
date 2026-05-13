import customtkinter as ctk
from tkinter import messagebox
from presenze_master.models import get_students, create_student, update_student, delete_student

_SORT_COLS = [("cognome", "Cognome", 200), ("nome", "Nome", 200), ("matricola", "Matricola", 120)]


class TabStudenti(ctk.CTkFrame):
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
        ctk.CTkButton(btn_row, text="+ Aggiungi studente",
                      command=self._add).pack(side="left")
        ctk.CTkButton(btn_row, text="Modifica selezionato",
                      command=self._edit).pack(side="left", padx=8)
        ctk.CTkButton(btn_row, text="Rimuovi selezionato",
                      fg_color="#c0392b",
                      command=self._remove).pack(side="left", padx=8)

        header = ctk.CTkFrame(self)
        header.pack(fill="x", padx=8)
        for key, text, w in _SORT_COLS:
            lbl = ctk.CTkLabel(header, text=self._col_label(key, text),
                               font=ctk.CTkFont(weight="bold"),
                               width=w, anchor="w", cursor="hand2")
            lbl.pack(side="left", padx=4)
            lbl.bind("<Button-1>", lambda e, k=key: self._sort_by(k))
            self._header_labels[key] = (lbl, text)

        self.scroll = ctk.CTkScrollableFrame(self)
        self.scroll.pack(fill="both", expand=True, padx=8, pady=4)
        self._rows = []
        self._selected_id = None
        self._students = []

    def _col_label(self, key, text):
        if key == self._sort_col:
            return text + (" ▲" if self._sort_asc else " ▼")
        return text

    def _sort_by(self, col):
        if self._sort_col == col:
            self._sort_asc = not self._sort_asc
        else:
            self._sort_col = col
            self._sort_asc = True
        for key, (lbl, text) in self._header_labels.items():
            lbl.configure(text=self._col_label(key, text))
        self._refresh()

    def _refresh(self):
        for w in self.scroll.winfo_children():
            w.destroy()
        self._rows = []
        self._selected_id = None
        self._students = get_students(self.conn, self.cls["id"])
        self._students.sort(
            key=lambda s: (s.get(self._sort_col) or "").lower(),
            reverse=not self._sort_asc
        )
        for st in self._students:
            row_frame = ctk.CTkFrame(self.scroll, cursor="hand2")
            row_frame.pack(fill="x", pady=1)
            ctk.CTkLabel(row_frame, text=st["cognome"], width=200, anchor="w").pack(side="left", padx=4)
            ctk.CTkLabel(row_frame, text=st["nome"], width=200, anchor="w").pack(side="left", padx=4)
            ctk.CTkLabel(row_frame, text=st.get("matricola", ""), width=120, anchor="w").pack(side="left", padx=4)
            sid = st["id"]
            row_frame.bind("<Button-1>", lambda e, f=row_frame, i=sid: self._select(f, i))
            for child in row_frame.winfo_children():
                child.bind("<Button-1>", lambda e, f=row_frame, i=sid: self._select(f, i))
            self._rows.append((row_frame, sid))

    def _select(self, frame, student_id):
        for f, _ in self._rows:
            f.configure(fg_color="transparent")
        frame.configure(fg_color=("#3a7ebf", "#1f538d"))
        self._selected_id = student_id

    def _add(self):
        from presenze_master.gui.dialogs import StudentDialog
        dlg = StudentDialog(self)
        if dlg.result:
            create_student(self.conn, self.cls["id"],
                           dlg.result["nome"], dlg.result["cognome"],
                           dlg.result.get("matricola", ""))
            self._refresh()

    def _edit(self):
        if not self._selected_id:
            messagebox.showinfo("Info", "Seleziona uno studente.")
            return
        st = next((s for s in self._students if s["id"] == self._selected_id), None)
        if st is None:
            return
        from presenze_master.gui.dialogs import StudentDialog
        dlg = StudentDialog(self, defaults=dict(st))
        if dlg.result:
            update_student(self.conn, self._selected_id,
                           dlg.result["nome"], dlg.result["cognome"],
                           dlg.result.get("matricola", ""))
            self._refresh()

    def _remove(self):
        if not self._selected_id:
            messagebox.showinfo("Info", "Seleziona uno studente.")
            return
        if messagebox.askyesno("Conferma", "Rimuovere lo studente? Le presenze associate saranno eliminate."):
            delete_student(self.conn, self._selected_id)
            self._refresh()
