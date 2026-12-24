"""Interface web locale, pour un seul utilisateur."""
import secrets
import time

from flask import Flask, abort, render_template, request, session

from .generator import generate
from .vault import Vault, VaultError

TIMEOUT = 300


def create_app(path: str) -> Flask:
    app = Flask(__name__)
    app.config.update(SECRET_KEY=secrets.token_hex(32), SESSION_COOKIE_SAMESITE="Strict",
                      TRUSTED_HOSTS=["127.0.0.1", "localhost"])
    state = {"vault": None, "owner": None, "seen": 0.0}

    def lock():
        if state["vault"]:
            state["vault"].close()
        state.update(vault=None, owner=None)
        session.clear()

    @app.route("/", methods=["GET", "POST"])
    def index():
        message, revealed = "", None
        token = session.setdefault("csrf", secrets.token_hex(16))
        if state["vault"] and time.time() - state["seen"] > TIMEOUT:
            lock()
            token = session.setdefault("csrf", secrets.token_hex(16))
        unlocked = state["vault"] is not None and session.get("owner") == state["owner"]
        if request.method == "POST":
            form = request.form
            if not secrets.compare_digest(form.get("csrf", ""), token):
                abort(400)
            action, name = form.get("action"), form.get("name", "").strip()
            try:
                if action == "unlock":
                    vault = Vault(path, form.get("master", ""))
                    if state["vault"]:
                        state["vault"].close()
                    state.update(vault=vault, owner=secrets.token_hex(16))
                    session["owner"], unlocked = state["owner"], True
                elif not unlocked:
                    message = "Coffre verrouillé. Déverrouillez-le."
                elif action == "lock":
                    lock()
                    token = session.setdefault("csrf", secrets.token_hex(16))
                    unlocked = False
                elif action == "add":
                    if not name:
                        raise VaultError("Le nom est obligatoire.")
                    state["vault"].add(name, form.get("username", ""),
                                       form.get("password") or generate())
                    message = "Entrée ajoutée."
                elif action == "show":
                    revealed = {"name": name, **state["vault"].get(name)}
                elif action == "delete":
                    state["vault"].delete(name)
                    message = "Entrée supprimée."
            except VaultError as error:
                message = str(error)
        entries, problems = [], {}
        if unlocked:
            state["seen"] = time.time()
            entries, problems = state["vault"].list(), state["vault"].audit()
        return render_template("index.html", unlocked=unlocked, csrf=token, message=message,
                               entries=entries, problems=problems, revealed=revealed)

    @app.after_request
    def no_cache(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    return app
