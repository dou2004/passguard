import re

from passguard.vault import Vault
from passguard.web import create_app

MASTER = "phrase-secrete-de-test"


def test_web(tmp_path):
    path = str(tmp_path / "v.db")
    Vault(path, MASTER, create=True).close()
    client = create_app(path).test_client()
    assert client.post("/", data={"action": "unlock"}).status_code == 400  # sans jeton CSRF
    csrf = re.search(r'name="csrf" value="(\w+)"', client.get("/").text).group(1)
    client.post("/", data={"csrf": csrf, "action": "unlock", "master": MASTER})
    page = client.post("/", data={"csrf": csrf, "action": "add", "name": "demo"}).text
    assert "Entrée ajoutée." in page
