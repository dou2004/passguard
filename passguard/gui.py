"""Application de bureau PassGuard (Tkinter)."""
import sys
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, simpledialog, ttk

from passguard.generator import generate
from passguard.vault import Vault, VaultError

# Version .exe : coffre dans le dossier utilisateur ; sinon à la racine du projet.
FOLDER = Path.home() / "PassGuard" if getattr(sys, "frozen", False) else Path(__file__).parent.parent
TIMEOUT = 300


class EntryDialog(simpledialog.Dialog):
    def __init__(self, parent, title, name="", username="", password=""):
        self.values = (name, username, password)
        super().__init__(parent, title)

    def body(self, frame):
        self.fields = []
        labels = ("Nom", "Identifiant", "Mot de passe (vide = généré)")
        for row, (label, value) in enumerate(zip(labels, self.values)):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=3)
            field = ttk.Entry(frame, width=32, show="•" if row == 2 else "")
            field.insert(0, value)
            field.grid(row=row, column=1, padx=6)
            self.fields.append(field)
        if self.values[0]:
            self.fields[0].state(["readonly"])
        return self.fields[1 if self.values[0] else 0]

    def apply(self):
        name, username, password = (f.get() for f in self.fields)
        self.result = (name.strip(), username, password or generate())


class App(tk.Tk):
    def __init__(self, path: Path = FOLDER / "vault.db"):
        super().__init__()
        self.path, self.vault, self.frame, self.copied = path, None, None, None
        self.seen = time.time()
        self.title("PassGuard")
        self.geometry("620x420")
        self.bind_all("<Any-KeyPress>", self.touch)
        self.bind_all("<Any-ButtonPress>", self.touch)
        self.protocol("WM_DELETE_WINDOW", self.quit_app)
        self.show_login()
        self.after(1000, self.check_idle)

    def new_frame(self):
        if self.frame:
            self.frame.destroy()
        self.frame = ttk.Frame(self, padding=16)
        self.frame.pack(fill="both", expand=True)

    def show_login(self):
        self.new_frame()
        creating = not self.path.exists()
        ttk.Label(self.frame, text="PassGuard", font=("Segoe UI", 20, "bold")).pack(pady=(60, 12))
        ttk.Label(self.frame, text="Choisissez un mot de passe maître (12 caractères minimum)"
                  if creating else "Mot de passe maître").pack()
        fields = [ttk.Entry(self.frame, show="•", width=34) for _ in range(2 if creating else 1)]
        for field in fields:
            field.pack(pady=4)
            field.bind("<Return>", lambda _: unlock())
        fields[0].focus()

        def unlock():
            if creating and fields[0].get() != fields[1].get():
                return messagebox.showerror("PassGuard", "Les mots de passe ne correspondent pas.")
            try:
                self.path.parent.mkdir(exist_ok=True)
                self.vault = Vault(str(self.path), fields[0].get(), create=creating)
            except VaultError as error:
                return messagebox.showerror("PassGuard", str(error))
            self.show_vault()

        ttk.Button(self.frame, text="Créer le coffre" if creating else "Déverrouiller",
                   command=unlock).pack(pady=8)

    def show_vault(self):
        self.new_frame()
        bar = ttk.Frame(self.frame)
        bar.pack(fill="x", pady=(0, 8))
        for text, command in (("Ajouter", self.add), ("Modifier", self.edit),
                              ("Afficher", self.show), ("Copier", self.copy),
                              ("Supprimer", self.delete), ("Verrouiller", self.lock)):
            ttk.Button(bar, text=text, command=command, width=11).pack(side="left", padx=2)
        self.table = ttk.Treeview(self.frame, columns=("name", "audit"), show="headings",
                                  selectmode="browse")
        self.table.heading("name", text="Nom")
        self.table.heading("audit", text="Audit")
        self.table.pack(fill="both", expand=True)
        self.refresh()

    def refresh(self):
        self.table.delete(*self.table.get_children())
        problems = self.vault.audit()
        for name in self.vault.list():
            self.table.insert("", "end", iid=name,
                              values=(name, ", ".join(problems.get(name, [])) or "correct"))

    def selected(self):
        selection = self.table.selection()
        if not selection:
            messagebox.showinfo("PassGuard", "Sélectionnez d'abord une entrée.")
            return None
        return selection[0]

    def add(self):
        result = EntryDialog(self, "Ajouter").result
        if not result or not self.vault:
            return
        if not result[0]:
            return messagebox.showerror("PassGuard", "Le nom est obligatoire.")
        try:
            self.vault.add(*result)
        except VaultError as error:
            return messagebox.showerror("PassGuard", str(error))
        self.refresh()

    def edit(self):
        if name := self.selected():
            entry = self.vault.get(name)
            result = EntryDialog(self, "Modifier", name, entry["username"], entry["password"]).result
            if result and self.vault:
                self.vault.update(*result)
                self.refresh()

    def show(self):
        if name := self.selected():
            entry = self.vault.get(name)
            messagebox.showinfo(name, f"Identifiant : {entry['username']}\n"
                                      f"Mot de passe : {entry['password']}")

    def copy(self):
        if name := self.selected():
            self.clipboard_clear()
            self.copied = self.vault.get(name)["password"]
            self.clipboard_append(self.copied)
            self.after(30000, self.clear_clipboard)
            messagebox.showinfo("PassGuard", "Copié. Effacement dans 30 secondes.")

    def clear_clipboard(self):
        try:
            if self.copied and self.clipboard_get() == self.copied:
                self.clipboard_clear()
        except tk.TclError:
            pass

    def delete(self):
        name = self.selected()
        if name and messagebox.askyesno("PassGuard", f"Supprimer « {name} » ?") and self.vault:
            self.vault.delete(name)
            self.refresh()

    def lock(self):
        if self.vault:
            self.vault.close()
            self.vault = None
            for window in self.winfo_children():
                if isinstance(window, tk.Toplevel):
                    window.destroy()
            self.show_login()

    def touch(self, _event=None):
        self.seen = time.time()

    def check_idle(self):
        if time.time() - self.seen > TIMEOUT:
            self.lock()
        self.after(1000, self.check_idle)

    def quit_app(self):
        self.clear_clipboard()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
