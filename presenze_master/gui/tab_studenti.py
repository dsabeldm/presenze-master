import customtkinter as ctk
from tkinter import messagebox
from presenze_master.models import get_students, create_student, delete_student


class TabStudenti(ctk.CTkFrame):
    def __init__(self, parent, conn, cls):
        super().__init__(parent, fg_color="transparent")
        self.conn = conn
        self.cls = cls
        self._build()
        self._refresh()

    def _build(self):
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=8, pady=8)
        ctk.CTkButton(btn_row, text="+ Aggiungi studente",
                      command=self._add).pack(side="left")
        ctk.CTkButton(btn_row, text="Rimuovi selezionato",
                      fg_color="#c0392b",
                      command=self._remove).pack(side="left", padx=8)

        header = ctk.CTkFrame(self)
        header.pack(fill="x", padx=8)
        for col, text in [("cognome", "Cognome"), ("nome", "Nome")]:
            ctk.CTkLabel(header, text=text, font=ctk.CTkFont(weight="bold"),
                         width=200, anchor="w").pack(side="left", padx=4)

        self.scroll = ctk.CTkScrollableFrame(self)
        self.scroll.pack(fill="both", expand=True, padx=8, pady=4)
        self._rows = []
        self._selected_id = None

    def _refresh(self):
        for w in self.scroll.winfo_children():
            w.destroy()
        self._rows = []
        self._selected_id = None
        students = get_students(self.conn, self.cls["id"])
        for st in students:
            row_frame = ctk.CTkFrame(self.scroll, cursor="hand2")
            row_frame.pack(fill="x", pady=1)
            ctk.CTkLabel(row_frame, text=st["cognome"], width=200, anchor="w").pack(side="left", padx=4)
            ctk.CTkLabel(row_frame, text=st["nome"], width=200, anchor="w").pack(side="left", padx=4)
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
                           dlg.result["nome"], dlg.result["cognome"])
            self._refresh()

    def _remove(self):
        if not self._selected_id:
            messagebox.showinfo("Info", "Seleziona uno studente.")
            return
        if messagebox.askyesno("Conferma", "Rimuovere lo studente? Le presenze associate saranno eliminate."):
            delete_student(self.conn, self._selected_id)
            self._refresh()
