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
INK, TEAL, PALE, MUTED = "#12343b", "#1d6f75", "#f3f7f7", "#5b7074"
FONT = "Segoe UI"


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
        self.geometry("%dx%d" % (self.px(720), self.px(500)))
        self.minsize(self.px(640), self.px(420))
        self.apply_style()
        self.bind_all("<Any-KeyPress>", self.touch)
        self.bind_all("<Any-ButtonPress>", self.touch)
        self.protocol("WM_DELETE_WINDOW", self.quit_app)
        self.show_login()
        self.after(1000, self.check_idle)

    def px(self, value):
        return int(value * self.winfo_fpixels("1i") / 96)

    def apply_style(self):
        self.configure(bg=PALE)
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=PALE, foreground=INK, font=(FONT, 10))
        style.configure("TButton", padding=(12, 6), background="white", bordercolor="#c3d4d6")
        style.map("TButton", background=[("active", "#dcebec")])
        style.configure("Accent.TButton", background=TEAL, foreground="white", bordercolor=TEAL)
        style.map("Accent.TButton", background=[("active", INK)])
        style.configure("Danger.TButton", foreground="#a52a1a")
        style.configure("TEntry", padding=6, fieldbackground="white")
        style.configure("Treeview", rowheight=self.px(32), background="white",
                        fieldbackground="white", borderwidth=0)
        style.configure("Treeview.Heading", font=(FONT, 10, "bold"), padding=8, relief="flat")
        style.map("Treeview", background=[("selected", TEAL)], foreground=[("selected", "white")])

    def new_frame(self):
        if self.frame:
            self.frame.destroy()
        self.frame = ttk.Frame(self)
        self.frame.pack(fill="both", expand=True)

    def show_login(self):
        self.new_frame()
        creating = not self.path.exists()
        band = tk.Frame(self.frame, bg=INK)
        band.pack(fill="x")
        tk.Label(band, text="PassGuard", bg=INK, fg="white", font=(FONT, 24, "bold")).pack(pady=(34, 2))
        tk.Label(band, text="Votre coffre-fort de mots de passe", bg=INK, fg="#a9d3d6",
                 font=(FONT, 10)).pack(pady=(0, 28))
        box = ttk.Frame(self.frame, padding=24)
        box.pack()
        labels = ["Mot de passe maître"] + (["Confirmez le mot de passe"] if creating else [])
        fields = []
        for label in labels:
            ttk.Label(box, text=label).pack(anchor="w")
            field = ttk.Entry(box, show="•", width=36, font=(FONT, 11))
            field.pack(pady=(2, 8))
            field.bind("<Return>", lambda _: unlock())
            fields.append(field)
        fields[0].focus()
        visible = tk.BooleanVar()
        ttk.Checkbutton(box, text="Afficher la saisie", variable=visible,
                        command=lambda: [f.config(show="" if visible.get() else "•")
                                         for f in fields]).pack(anchor="w")

        def unlock():
            if creating and fields[0].get() != fields[1].get():
                return messagebox.showerror("PassGuard", "Les mots de passe ne correspondent pas.")
            try:
                self.path.parent.mkdir(exist_ok=True)
                self.vault = Vault(str(self.path), fields[0].get(), create=creating)
            except VaultError as error:
                return messagebox.showerror("PassGuard", str(error))
            self.show_vault()

        ttk.Button(box, text="Créer le coffre" if creating else "Déverrouiller",
                   style="Accent.TButton", command=unlock).pack(fill="x", pady=(12, 0))
        if creating:
            ttk.Label(box, text="12 caractères minimum. Il ne peut pas être récupéré.",
                      foreground=MUTED).pack(pady=(8, 0))

    def button(self, parent, text, command, style="TButton", side="left"):
        ttk.Button(parent, text=text, command=command, style=style).pack(side=side, padx=3)

    def show_vault(self):
        self.new_frame()
        band = tk.Frame(self.frame, bg=INK, padx=18, pady=12)
        band.pack(fill="x")
        tk.Label(band, text="PassGuard", bg=INK, fg="white", font=(FONT, 16, "bold")).pack(side="left")
        self.button(band, "Verrouiller", self.lock, side="right")
        top = ttk.Frame(self.frame, padding=(16, 14, 16, 8))
        top.pack(fill="x")
        ttk.Label(top, text="Rechercher").pack(side="left", padx=(0, 8))
        self.query = tk.StringVar()
        self.query.trace_add("write", lambda *_: self.refresh())
        ttk.Entry(top, textvariable=self.query, width=28).pack(side="left")
        self.button(top, "+ Nouvelle entrée", self.add, "Accent.TButton", "right")
        self.status = ttk.Label(self.frame, foreground=MUTED, padding=(16, 0, 16, 10))
        self.status.pack(side="bottom", anchor="w")
        bar = ttk.Frame(self.frame, padding=(13, 8))
        bar.pack(side="bottom", fill="x")
        self.button(bar, "Copier le mot de passe", self.copy, "Accent.TButton")
        self.button(bar, "Afficher", self.show)
        self.button(bar, "Modifier", self.edit)
        self.button(bar, "Supprimer", self.delete, "Danger.TButton", "right")
        self.table = ttk.Treeview(self.frame, columns=("name", "user", "audit"),
                                  show="headings", selectmode="browse")
        for column, title in (("name", "Nom"), ("user", "Identifiant"), ("audit", "Sécurité")):
            self.table.heading(column, text=title, anchor="w")
            self.table.column(column, width=self.px(180))
        self.table.tag_configure("risk", foreground="#a34a00")
        self.table.pack(fill="both", expand=True, padx=16)
        self.table.bind("<Double-1>", lambda e: self.table.identify_row(e.y) and self.copy())
        self.refresh()

    def refresh(self):
        self.table.delete(*self.table.get_children())
        problems, names = self.vault.audit(), self.vault.list()
        query = self.query.get().lower()
        for name in names:
            if query in name.lower():
                issues = ", ".join(problems.get(name, []))
                self.table.insert("", "end", iid=name, tags=("risk",) if issues else (),
                                  values=(name, self.vault.get(name)["username"],
                                          "⚠ " + issues if issues else "✓ correct"))
        self.status.config(text=f"{len(names)} entrée(s), {len(problems)} à corriger. "
                                "Double-cliquez sur une ligne pour copier son mot de passe."
                           if names else "Coffre vide. Cliquez sur « + Nouvelle entrée ».")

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


def main():
    if sys.platform == "win32":  # texte net sur les écrans haute résolution
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    App().mainloop()


if __name__ == "__main__":
    main()