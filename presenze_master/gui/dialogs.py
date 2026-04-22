import customtkinter as ctk
from tkinter import simpledialog


class ClassDialog(ctk.CTkToplevel):
    """Dialog per creare/modificare un master."""

    def __init__(self, parent, title="Master", defaults=None):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.minsize(340, 0)
        self.grab_set()
        self.result = None

        defaults = defaults or {}

        ctk.CTkLabel(self, text="Nome master:").pack(pady=(16, 2))
        self.nome_var = ctk.StringVar(value=defaults.get("nome", ""))
        ctk.CTkEntry(self, textvariable=self.nome_var, width=280).pack()

        ctk.CTkLabel(self, text="Monte ore totali:").pack(pady=(10, 2))
        self.ore_var = ctk.StringVar(value=str(defaults.get("monte_ore", 400)))
        ctk.CTkEntry(self, textvariable=self.ore_var, width=280).pack()

        ctk.CTkLabel(self, text="Soglia % (es. 80):").pack(pady=(10, 2))
        self.soglia_var = ctk.StringVar(value=str(defaults.get("soglia_percentuale", 80)))
        ctk.CTkEntry(self, textvariable=self.soglia_var, width=280).pack()

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=14)
        ctk.CTkButton(btn_frame, text="Annulla", width=100,
                      command=self.destroy).pack(side="left", padx=6)
        ctk.CTkButton(btn_frame, text="Salva", width=100,
                      command=self._save).pack(side="left", padx=6)

        self.update()
        self.geometry(f"340x{self.winfo_reqheight()}")
        self.wait_window()

    def _save(self):
        try:
            self.result = {
                "nome": self.nome_var.get().strip(),
                "monte_ore": float(self.ore_var.get()),
                "soglia": float(self.soglia_var.get()),
            }
            if not self.result["nome"]:
                raise ValueError
        except ValueError:
            from tkinter import messagebox
            messagebox.showerror("Errore", "Dati non validi.", parent=self)
            return
        self.destroy()


class StudentDialog(ctk.CTkToplevel):
    """Dialog per aggiungere uno studente."""

    def __init__(self, parent):
        super().__init__(parent)
        self.title("Nuovo studente")
        self.resizable(False, False)
        self.minsize(300, 0)
        self.grab_set()
        self.result = None

        ctk.CTkLabel(self, text="Cognome:").pack(pady=(16, 2))
        self.cognome_var = ctk.StringVar()
        ctk.CTkEntry(self, textvariable=self.cognome_var, width=240).pack()

        ctk.CTkLabel(self, text="Nome:").pack(pady=(8, 2))
        self.nome_var = ctk.StringVar()
        ctk.CTkEntry(self, textvariable=self.nome_var, width=240).pack()

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=12)
        ctk.CTkButton(btn_frame, text="Annulla", width=90,
                      command=self.destroy).pack(side="left", padx=6)
        ctk.CTkButton(btn_frame, text="Aggiungi", width=90,
                      command=self._save).pack(side="left", padx=6)

        self.update()
        self.geometry(f"300x{self.winfo_reqheight()}")
        self.wait_window()

    def _save(self):
        cognome = self.cognome_var.get().strip()
        nome = self.nome_var.get().strip()
        if not cognome or not nome:
            from tkinter import messagebox
            messagebox.showerror("Errore", "Cognome e nome obbligatori.", parent=self)
            return
        self.result = {"cognome": cognome, "nome": nome}
        self.destroy()


class SessionDialog(ctk.CTkToplevel):
    """Dialog per aggiungere/modificare una sessione."""

    def __init__(self, parent, defaults=None):
        super().__init__(parent)
        self.title("Sessione")
        self.resizable(False, False)
        self.minsize(320, 0)
        self.grab_set()
        self.result = None
        d = defaults or {}

        fields = [
            ("Data (AAAA-MM-GG):", "data", d.get("data", "")),
            ("Ora inizio:", "ora_inizio", d.get("ora_inizio", "09:00")),
            ("Uscita pranzo:", "ora_uscita_pranzo", d.get("ora_uscita_pranzo", "13:00")),
            ("Rientro pranzo:", "ora_rientro_pranzo", d.get("ora_rientro_pranzo", "14:00")),
            ("Ora fine:", "ora_fine", d.get("ora_fine", "18:00")),
        ]
        self._vars = {}
        for label, key, val in fields:
            ctk.CTkLabel(self, text=label).pack(pady=(6, 0))
            var = ctk.StringVar(value=val)
            ctk.CTkEntry(self, textvariable=var, width=260).pack()
            self._vars[key] = var

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=12)
        ctk.CTkButton(btn_frame, text="Annulla", width=90,
                      command=self.destroy).pack(side="left", padx=6)
        ctk.CTkButton(btn_frame, text="Salva", width=90,
                      command=self._save).pack(side="left", padx=6)

        self.update()
        self.geometry(f"320x{self.winfo_reqheight()}")
        self.wait_window()

    def _save(self):
        import re
        from datetime import datetime
        from tkinter import messagebox
        data = self._vars["data"].get().strip()
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", data):
            messagebox.showerror("Errore", "Formato data non valido (usa AAAA-MM-GG).", parent=self)
            return
        try:
            datetime.strptime(data, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Errore", f"Data non esistente: {data}", parent=self)
            return
        # Valida orari HH:MM
        for key in ["ora_inizio", "ora_uscita_pranzo", "ora_rientro_pranzo", "ora_fine"]:
            v = self._vars[key].get().strip()
            if not re.fullmatch(r"\d{2}:\d{2}", v):
                messagebox.showerror("Errore", f"Orario '{v}' non valido (usa HH:MM).", parent=self)
                return
            try:
                datetime.strptime(v, "%H:%M")
            except ValueError:
                messagebox.showerror("Errore", f"Orario '{v}' non esistente.", parent=self)
                return
        self.result = {k: v.get().strip() for k, v in self._vars.items()}
        self.destroy()
