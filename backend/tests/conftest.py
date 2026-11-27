"""Create a fresh database file or isolated PostgreSQL schema for each test session."""

import os
import secrets
import tempfile
from pathlib import Path
from uuid import uuid4
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from alembic import command
from alembic.config import Config

temporary = tempfile.TemporaryDirectory()
test_url = os.environ.get("TEST_DATABASE_URL")
schema = "leaf_test_" + uuid4().hex
if test_url:
    setup_engine = create_engine(test_url)
    with setup_engine.begin() as conn:
        conn.execute(text(f'CREATE SCHEMA "{schema}"'))
    url = make_url(test_url).update_query_dict({"options": "-csearch_path=" + schema})
    os.environ["DATABASE_URL"] = url.render_as_string(hide_password=False)
else:
    os.environ["DATABASE_URL"] = "sqlite:///" + temporary.name + "/test.db"
os.environ["JWT_SECRET"] = secrets.token_urlsafe(48)
os.environ["APP_ENV"] = "development"
os.environ["UPLOAD_DIR"] = temporary.name + "/uploads"
os.environ["RAZORPAY_KEY_ID"] = ""
os.environ["RAZORPAY_KEY_SECRET"] = ""

from fastapi.testclient import TestClient
from app.db import database, engine, Session
from app.main import app
from app.seed import seed


@pytest.fixture(scope="session", autouse=True)
def migrated():
    command.upgrade(Config("alembic.ini"), "head")
    with Session() as db:
        seed(db, demo=True)
    yield
    engine.dispose()
    if test_url:
        with setup_engine.begin() as conn:
            conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        setup_engine.dispose()
    temporary.cleanup()


@pytest.fixture
def c():
    # Each request commits its savepoint, while the test owns the outer transaction.
    from sqlalchemy.orm import Session as OrmSession

    with engine.connect() as conn:
        tx = conn.begin()
        if engine.dialect.name == "sqlite":
            conn.exec_driver_sql("BEGIN")

        def override():
            with OrmSession(
                bind=conn,
                join_transaction_mode="create_savepoint",
                expire_on_commit=False,
            ) as db:
                yield db

        app.dependency_overrides[database] = override
        with TestClient(app, base_url="http://testserver/api/") as client:
            yield client
        app.dependency_overrides.clear()
        tx.rollback()


def login(c, email, password):
    response = c.post("auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer " + response.json()["token"]}


@pytest.fixture
def customer(c):
    return login(c, "customer@curryleaf.example", "CustomerDemo!24")


@pytest.fixture
def admin(c):
    return login(c, "admin@curryleaf.example", "KitchenDemo!24")
