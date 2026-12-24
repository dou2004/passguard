import secrets
import string

SYMBOLS = "!@#$%^&*-_=+?"
GROUPS = (string.ascii_lowercase, string.ascii_uppercase, string.digits, SYMBOLS)


def generate(length: int = 20) -> str:
    if length < 12:
        raise ValueError("Longueur minimale : 12.")
    alphabet = "".join(GROUPS)
    while True:
        password = "".join(secrets.choice(alphabet) for _ in range(length))
        if all(any(c in group for c in password) for group in GROUPS):
            return password
