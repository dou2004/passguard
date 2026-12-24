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
INK, TEAL, PALE, MUTED = "#141936", "#5b45e0", "#0c0f24", "#9aa3cf"
PANEL, TEXT, LINE = "#171d40", "#eef0ff", "#2b3266"
GREEN, AMBER, RED = "#3ddc97", "#ffc857", "#ff6b7a"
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
        self.geometry("%dx%d" % (self.px(1120), self.px(700)))
        self.minsize(self.px(1000), self.px(640))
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
        self.option_add("*Background", PANEL)
        self.option_add("*Foreground", TEXT)
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=PALE, foreground=TEXT, font=(FONT, 10),
                        bordercolor=LINE, lightcolor=LINE, darkcolor=LINE)
        style.configure("TButton", padding=(12, 6), background=PANEL)
        style.map("TButton", background=[("active", LINE)])
        style.configure("Accent.TButton", background=TEAL)
        style.map("Accent.TButton", background=[("active", "#7560f5")])
        style.configure("TEntry", padding=6, fieldbackground=INK, insertcolor=TEXT)
        style.map("TEntry", fieldbackground=[("readonly", PANEL)])
        style.map("TCheckbutton", background=[("active", PALE)])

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

    def label(self, parent, text, size=10, color=TEXT, bold=False, bg=PANEL, **pack):
        widget = tk.Label(parent, text=text, bg=bg, fg=color,
                          font=(FONT, size, "bold" if bold else "normal"))
        widget.pack(**(pack or {"anchor": "w"}))
        return widget

    def flat(self, parent, text, command, bg=PANEL, **pack):
        widget = tk.Button(parent, text=text, command=command, bg=bg, fg=TEXT, relief="flat", bd=0,
                           activebackground=TEAL, activeforeground=TEXT, cursor="hand2",
                           font=(FONT, 10), padx=10, pady=6)
        widget.pack(**pack)
        return widget

    def card(self, parent, **pack):
        frame = tk.Frame(parent, bg=PANEL, padx=16, pady=12,
                         highlightthickness=1, highlightbackground=LINE)
        frame.pack(**pack)
        return frame

    def show_vault(self):
        self.new_frame()
        self.only_risks = False
        side = tk.Frame(self.frame, bg=INK, width=self.px(200), padx=14, pady=24)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        self.label(side, "🔐", 30, bg=INK, anchor="center")
        self.label(side, "PassGuard", 17, bold=True, bg=INK, anchor="center")
        self.label(side, "Coffre chiffré", 9, MUTED, bg=INK, anchor="center", pady=(0, 24))
        for text, command in (("🏠  Coffre", lambda: self.filter(False)),
                              ("🎲  Générer", self.new_password),
                              ("🛡  À corriger", lambda: self.filter(True)),
                              ("⚙  Mot de passe maître", self.change_master),
                              ("ℹ  À propos", self.about)):
            self.flat(side, text, command, INK, fill="x", pady=2).config(anchor="w")
        self.flat(side, "🔒  Verrouiller", self.lock, PANEL, side="bottom", fill="x")

        main = tk.Frame(self.frame, bg=PALE, padx=20, pady=18)
        main.pack(side="left", fill="both", expand=True)
        self.label(main, "Bon retour 👋", 20, bold=True, bg=PALE)
        self.label(main, "Votre coffre est déverrouillé.", 10, MUTED, bg=PALE)
        stats = tk.Frame(main, bg=PALE)
        stats.pack(fill="x", pady=14)
        self.stats = []
        for title, color in (("Mots de passe", "#6ea8ff"), ("Faibles", RED),
                             ("Réutilisés", AMBER), ("Score de sécurité", GREEN)):
            box = self.card(stats, side="left", fill="x", expand=True, padx=(0, 10))
            self.stats.append(self.label(box, "0", 22, color, True))
            self.label(box, title, 9, MUTED)

        right = tk.Frame(main, bg=PALE, width=self.px(250))
        right.pack(side="right", fill="y")
        right.pack_propagate(False)
        generator = self.card(right, fill="x")
        self.label(generator, "✨ Mot de passe fort", 12, bold=True)
        self.generated = tk.StringVar(value=generate())
        tk.Entry(generator, textvariable=self.generated, state="readonly", readonlybackground=INK,
                 fg=TEXT, relief="flat", font=("Consolas", 11)).pack(fill="x", pady=10, ipady=7)
        self.flat(generator, "Générer un nouveau", self.new_password, TEAL, fill="x")
        self.flat(generator, "Copier", lambda: self.put_clipboard(self.generated.get()),
                  fill="x", pady=(4, 0))
        alert = self.card(right, fill="x", pady=12)
        self.alert = self.label(alert, "", 10)

        table = self.card(main, side="left", fill="both", expand=True, padx=(0, 12))
        top = tk.Frame(table, bg=PANEL)
        top.pack(fill="x", pady=(0, 8))
        self.label(top, "Mes mots de passe", 13, bold=True, side="left")
        self.flat(top, "+ Ajouter", self.add, TEAL, side="right")
        self.query = tk.StringVar()
        self.query.trace_add("write", lambda *_: self.refresh())
        self.label(table, "🔍 Rechercher", 9, MUTED)
        ttk.Entry(table, textvariable=self.query).pack(fill="x", pady=(2, 8))
        canvas = tk.Canvas(table, bg=PANEL, highlightthickness=0)
        scroll = ttk.Scrollbar(table, command=canvas.yview)
        scroll.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)
        canvas.configure(yscrollcommand=scroll.set)
        self.rows = tk.Frame(canvas, bg=PANEL)
        window = canvas.create_window(0, 0, window=self.rows, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(window, width=e.width))
        self.rows.bind("<Configure>", lambda _: canvas.configure(scrollregion=canvas.bbox("all")))
        self.bind_all("<MouseWheel>", lambda e: canvas.winfo_exists() and
                      self.rows.winfo_height() > canvas.winfo_height() and
                      canvas.yview_scroll(-e.delta // 120, "units"))
        self.refresh()

    def refresh(self):
        for row in self.rows.winfo_children():
            row.destroy()
        names, problems = self.vault.list(), self.vault.audit()
        weak = sum("faible" in p for p in problems.values())
        reused = sum("réutilisé" in p for p in problems.values())
        score = f"{round(100 * (len(names) - len(problems)) / len(names))} %" if names else "—"
        for widget, value in zip(self.stats, (len(names), weak, reused, score)):
            widget.config(text=value)
        self.alert.config(text=f"⚠ Alerte de sécurité\n{weak} faible(s), {reused} réutilisé(s)"
                          if problems else "✓ Aucun problème détecté",
                          fg=RED if problems else GREEN, justify="left")
        query = self.query.get().lower()
        for name in names:
            if query not in name.lower() or (self.only_risks and name not in problems):
                continue
            entry = self.vault.get(name)
            if "faible" in problems.get(name, []):
                level, color = "Faible", RED
            elif name in problems or len(entry["password"]) < 16:
                level, color = "Moyen", AMBER
            else:
                level, color = "Fort", GREEN
            row = tk.Frame(self.rows, bg=PANEL, pady=6)
            row.pack(fill="x")
            tk.Label(row, text=name[0].upper(), bg=TEAL, fg=TEXT, width=3,
                     font=(FONT, 12, "bold"), pady=5).pack(side="left", padx=(0, 10))
            for icon, action in (("🗑", self.delete), ("✏", self.edit),
                                 ("📋", self.copy), ("👁", self.show)):
                self.flat(row, icon, lambda n=name, a=action: self.run(n, a), side="right")
            self.label(row, f"● {level}", 9, color, True, side="right", padx=8)
            self.label(row, name, 11, bold=True)
            self.label(row, entry["username"], 9, MUTED)
            tk.Frame(self.rows, bg=LINE, height=1).pack(fill="x")
        if not self.rows.winfo_children():
            self.label(self.rows, "Aucune entrée à afficher.", 10, MUTED, pady=30)

    def run(self, name, action):
        self.current = name
        action()

    def selected(self):
        return self.current

    def filter(self, only_risks):
        self.only_risks = only_risks
        self.refresh()

    def new_password(self):
        self.generated.set(generate())

    def change_master(self):
        first = simpledialog.askstring("PassGuard", "Nouveau mot de passe maître :", show="•", parent=self)
        if not first or not self.vault:
            return
        second = simpledialog.askstring("PassGuard", "Confirmez :", show="•", parent=self)
        if first != second or not self.vault:
            return messagebox.showerror("PassGuard", "Les mots de passe ne correspondent pas.")
        try:
            self.vault.change_master(first)
        except VaultError as error:
            return messagebox.showerror("PassGuard", str(error))
        messagebox.showinfo("PassGuard", "Mot de passe maître modifié.")

    def about(self):
        messagebox.showinfo("À propos", "PassGuard\nPython, Argon2id et AES-256-GCM.\n"
                                        "Projet d'apprentissage.")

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
            self.put_clipboard(self.vault.get(name)["password"])

    def put_clipboard(self, text):
        self.clipboard_clear()
        self.copied = text
        self.clipboard_append(text)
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