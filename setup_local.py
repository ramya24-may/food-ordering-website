"""Create development configuration once. Never overwrite an existing installation."""

import secrets
from pathlib import Path

root = Path(__file__).resolve().parent
password = secrets.token_hex(20)
content = (
    (root / ".env.example")
    .read_text()
    .replace("REPLACE_DB_PASSWORD", password)
    .replace("JWT_SECRET=\n", f"JWT_SECRET={secrets.token_urlsafe(48)}\n")
)
try:
    with (root / ".env").open("x") as file:
        file.write(content)
    (root / ".env").chmod(0o600)
    print("Created .env. Start the project using the README.")
except FileExistsError:
    print("Kept existing .env.")
