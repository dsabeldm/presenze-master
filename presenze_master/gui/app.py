import customtkinter as ctk
from tkinter import messagebox, filedialog
from presenze_master.models import (
    get_classes, create_class, update_class, delete_class
)
from presenze_master.excel import export_all, import_all
from pathlib import Path


class App(ctk.CTk):
    def __init__(self, conn):
        super().__init__()
        self.conn = conn
        self.title("Gestione Presenze Master")
        self.geometry("1100x680")
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self._build_layout()
        self._refresh_classes()

    def _build_layout(self):
        # Header
        header = ctk.CTkFrame(self, height=44)
        header.pack(fill="x", padx=8, pady=(8, 0))

        ctk.CTkLabel(header, text="Gestione Presenze Master",
                     font=ctk.CTkFont(size=16, weight="bold")).pack(side="left", padx=12)

        ctk.CTkButton(header, text="Importa", width=100,
                      command=self._import).pack(side="right", padx=6, pady=6)
        ctk.CTkButton(header, text="Esporta tutto", width=120,
                      command=self._export_all).pack(side="right", padx=0, pady=6)

        # Body
        body = ctk.CTkFrame(self)
        body.pack(fill="both", expand=True, padx=8, pady=8)

        # Sidebar
        self.sidebar = ctk.CTkFrame(body, width=220)
        self.sidebar.pack(side="left", fill="y", padx=(0, 8))
        self.sidebar.pack_propagate(False)

        ctk.CTkLabel(self.sidebar, text="Master",
                     font=ctk.CTkFont(weight="bold")).pack(pady=(12, 4))

        self.class_listbox = ctk.CTkScrollableFrame(self.sidebar)
        self.class_listbox.pack(fill="both", expand=True, padx=4)

        btn_frame = ctk.CTkFrame(self.sidebar)
        btn_frame.pack(fill="x", padx=4, pady=8)
        ctk.CTkButton(btn_frame, text="+ Nuovo", command=self._new_class).pack(fill="x", pady=2)
        ctk.CTkButton(btn_frame, text="Rinomina", command=self._rename_class).pack(fill="x", pady=2)
        ctk.CTkButton(btn_frame, text="Elimina", fg_color="#c0392b",
                      command=self._delete_class).pack(fill="x", pady=2)

        # Main area
        self.main_area = ctk.CTkFrame(body)
        self.main_area.pack(side="left", fill="both", expand=True)

        self.no_class_label = ctk.CTkLabel(
            self.main_area, text="Seleziona o crea un master",
            font=ctk.CTkFont(size=14))
        self.no_class_label.pack(expand=True)

        self.tabview = None
        self.selected_class = None
        self._class_buttons = {}

    def _refresh_classes(self):
        for w in self.class_listbox.winfo_children():
            w.destroy()
        self._class_buttons = {}
        classes = get_classes(self.conn)
        for cls in classes:
            btn = ctk.CTkButton(
                self.class_listbox,
                text=cls["nome"],
                anchor="w",
                fg_color="transparent",
                hover_color=("#3a7ebf", "#1f538d"),
                command=lambda c=cls: self._select_class(c)
            )
            btn.pack(fill="x", pady=2)
            self._class_buttons[cls["id"]] = btn

        if self.selected_class:
            existing = [c for c in classes if c["id"] == self.selected_class["id"]]
            if existing:
                self._select_class(existing[0])
            else:
                self.selected_class = None
                self._show_no_class()

    def _show_no_class(self):
        if self.tabview:
            self.tabview.destroy()
            self.tabview = None
        self.no_class_label.pack(expand=True)

    def _select_class(self, cls):
        self.selected_class = cls
        self.no_class_label.pack_forget()
        if self.tabview:
            self.tabview.destroy()

        self.tabview = ctk.CTkTabview(self.main_area)
        self.tabview.pack(fill="both", expand=True)

        from presenze_master.gui.tab_studenti import TabStudenti
        from presenze_master.gui.tab_sessioni import TabSessioni
        from presenze_master.gui.tab_presenze import TabPresenze
        from presenze_master.gui.tab_report import TabReport

        for name in ["Studenti", "Sessioni", "Presenze", "Report"]:
            self.tabview.add(name)

        TabStudenti(self.tabview.tab("Studenti"), self.conn, cls).pack(fill="both", expand=True)
        TabSessioni(self.tabview.tab("Sessioni"), self.conn, cls).pack(fill="both", expand=True)
        self._tab_presenze = TabPresenze(self.tabview.tab("Presenze"), self.conn, cls)
        self._tab_presenze.pack(fill="both", expand=True)
        self._tab_report = TabReport(self.tabview.tab("Report"), self.conn, cls)
        self._tab_report.pack(fill="both", expand=True)

        self.tabview.configure(command=self._on_tab_change)

    def _on_tab_change(self):
        tab = self.tabview.get()
        if tab == "Presenze":
            self._tab_presenze._refresh_sessions()
        elif tab == "Report":
            self._tab_report._refresh()

    def _new_class(self):
        from presenze_master.gui.dialogs import ClassDialog
        dlg = ClassDialog(self, title="Nuovo master")
        if dlg.result:
            create_class(self.conn, dlg.result["nome"],
                         dlg.result["monte_ore"], dlg.result["soglia"])
            self._refresh_classes()

    def _rename_class(self):
        if not self.selected_class:
            messagebox.showinfo("Info", "Seleziona prima un master.")
            return
        from presenze_master.gui.dialogs import ClassDialog
        dlg = ClassDialog(self, title="Modifica master",
                          defaults=self.selected_class)
        if dlg.result:
            update_class(self.conn, self.selected_class["id"],
                         dlg.result["nome"], dlg.result["monte_ore"], dlg.result["soglia"])
            self._refresh_classes()

    def _delete_class(self):
        if not self.selected_class:
            return
        if messagebox.askyesno("Conferma", f"Eliminare '{self.selected_class['nome']}'?\nTutti i dati saranno persi."):
            delete_class(self.conn, self.selected_class["id"])
            self.selected_class = None
            self._refresh_classes()

    def _export_all(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            title="Salva backup"
        )
        if path:
            export_all(self.conn, Path(path))
            messagebox.showinfo("OK", "Export completato.")

    def _import(self):
        path = filedialog.askopenfilename(
            filetypes=[("Excel", "*.xlsx")],
            title="Importa backup"
        )
        if path:
            import_all(self.conn, Path(path))
            messagebox.showinfo("OK", "Import completato.")
            self._refresh_classes()
