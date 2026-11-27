"""Provision an administrator interactively on a trusted application host."""

from getpass import getpass
from .auth import hasher
from .db import Session
from .models import User
from .schemas import Register


def main():
    data = Register(
        name=input("Administrator name: "),
        email=input("Email: "),
        password=getpass("New password (10+ characters): "),
    )
    with Session() as db:
        if db.query(User).filter_by(email=data.email.lower()).first():
            raise SystemExit(
                "Email already registered. Choose a new administrator email."
            )
        db.add(
            User(
                name=data.name,
                email=data.email.lower(),
                password_hash=hasher.hash(data.password),
                role="admin",
            )
        )
        db.commit()
    print("Administrator created.")


if __name__ == "__main__":
    main()
