import asyncio
import os
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

# Ensure src/ is on sys.path and required settings env vars exist for test runs
SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

os.environ.setdefault("PROJECT_NAME", "FastAPI Todo App")
os.environ.setdefault("PROJECT_DOMAIN", "localhost")
os.environ.setdefault("USE_SQLITE", "true")

from app.database import Base, get_axentra_db
from app.routers import routers
import modules.V1.AuthManager.models  # noqa: F401  # Register User model with Base.metadata
import modules.V1.TodoManager.models  # noqa: F401  # Register Todo model with Base.metadata


@pytest.fixture()
def raw_client():
    """Create an unauthenticated FastAPI TestClient backed by an in-memory SQLite DB."""
    test_engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    TestingAsyncSession = sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async def init_models():
        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def drop_models():
        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        await test_engine.dispose()

    asyncio.run(init_models())

    app = FastAPI(title="Todo Test App", docs_url="/docs", redoc_url="/redoc")
    routers(app)

    async def override_get_axentra_db():
        async with TestingAsyncSession() as session:
            yield session

    app.dependency_overrides[get_axentra_db] = override_get_axentra_db

    with TestClient(app) as test_client:
        yield test_client

    asyncio.run(drop_models())


@pytest.fixture()
def client(raw_client: TestClient):
    """Register a test user and return an authenticated TestClient."""
    reg_resp = raw_client.post(
        "/api/v1/auth/register",
        json={
            "email": "tester@example.com",
            "password": "password123",
            "confirm_password": "password123",
        },
    )
    assert reg_resp.status_code == 201
    token = reg_resp.json()["data"]["access_token"]
    raw_client.headers.update({"Authorization": f"Bearer {token}"})
    return raw_client


def test_auth_bootstrap_register_login_and_protection(raw_client: TestClient):
    status_before = raw_client.get("/api/v1/auth/status")
    assert status_before.status_code == 200
    assert status_before.json()["data"]["has_users"] is False

    assert raw_client.get("/api/v1/todos/").status_code == 401

    mismatch_resp = raw_client.post(
        "/api/v1/auth/register",
        json={
            "email": "user@example.com",
            "password": "password123",
            "confirm_password": "different123",
        },
    )
    assert mismatch_resp.status_code == 422

    reg_resp = raw_client.post(
        "/api/v1/auth/register",
        json={
            "email": "user@example.com",
            "password": "password123",
            "confirm_password": "password123",
        },
    )
    assert reg_resp.status_code == 201

    status_after = raw_client.get("/api/v1/auth/status")
    assert status_after.status_code == 200
    assert status_after.json()["data"]["has_users"] is True

    dup_resp = raw_client.post(
        "/api/v1/auth/register",
        json={
            "email": "user@example.com",
            "password": "password123",
            "confirm_password": "password123",
        },
    )
    assert dup_resp.status_code == 409

    bad_login = raw_client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401

    good_login = raw_client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "password123"},
    )
    assert good_login.status_code == 200
    token = good_login.json()["data"]["access_token"]
    me_resp = raw_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["data"]["email"] == "user@example.com"


def test_docs_and_openapi_load(client: TestClient):
    docs_resp = client.get("/docs")
    assert docs_resp.status_code == 200

    openapi_resp = client.get("/openapi.json")
    assert openapi_resp.status_code == 200
    paths = openapi_resp.json()["paths"]
    assert "/api/v1/todos/" in paths
    assert "/api/v1/todos/summary" in paths
    assert "/api/v1/todos/{todo_id}" in paths


def test_create_todo_and_defaults(client: TestClient):
    resp = client.post(
        "/api/v1/todos/",
        json={
            "title": "Buy groceries",
            "description": "Milk, eggs, bread",
            "is_completed": False,
            "priority": "high",
        },
    )
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["id"] == 1
    assert data["title"] == "Buy groceries"
    assert data["priority"] == "high"


def test_list_filter_priority_summary_and_get_single_todo(client: TestClient):
    client.post("/api/v1/todos/", json={"title": "Task 1", "is_completed": False, "priority": "low"})
    client.post("/api/v1/todos/", json={"title": "Task 2", "is_completed": True, "priority": "high"})
    client.post("/api/v1/todos/", json={"title": "Task 3", "is_completed": False, "priority": "medium"})

    priority_resp = client.get("/api/v1/todos/?priority=high")
    assert priority_resp.status_code == 200
    assert [t["title"] for t in priority_resp.json()["data"]] == ["Task 2"]

    summary_resp = client.get("/api/v1/todos/summary")
    assert summary_resp.status_code == 200
    assert summary_resp.json()["data"] == {
        "total": 3,
        "active": 2,
        "completed": 1,
        "high": 1,
        "medium": 1,
        "low": 1,
    }


def test_put_full_update_todo(client: TestClient):
    create_resp = client.post(
        "/api/v1/todos/",
        json={"title": "Original", "description": "Old desc", "is_completed": False, "priority": "low"},
    )
    todo_id = create_resp.json()["data"]["id"]

    put_resp = client.put(
        f"/api/v1/todos/{todo_id}",
        json={
            "title": "Replaced Title",
            "description": "Replaced desc",
            "is_completed": True,
            "priority": "high",
        },
    )
    assert put_resp.status_code == 200
    assert put_resp.json()["data"]["title"] == "Replaced Title"


def test_patch_partial_update_todo(client: TestClient):
    create_resp = client.post(
        "/api/v1/todos/",
        json={"title": "Keep Title", "description": "Keep Description", "is_completed": False, "priority": "medium"},
    )
    todo_id = create_resp.json()["data"]["id"]

    patch_resp = client.patch(f"/api/v1/todos/{todo_id}", json={"is_completed": True})
    assert patch_resp.status_code == 200
    data = patch_resp.json()["data"]
    assert data["is_completed"] is True
    assert data["title"] == "Keep Title"


def test_delete_todo(client: TestClient):
    create_resp = client.post("/api/v1/todos/", json={"title": "To Delete"})
    todo_id = create_resp.json()["data"]["id"]

    assert client.delete(f"/api/v1/todos/{todo_id}").status_code == 200
    assert client.get(f"/api/v1/todos/{todo_id}").status_code == 404


def test_due_date_future_accepted_and_past_rejected(client: TestClient):
    past_resp = client.post(
        "/api/v1/todos/",
        json={"title": "Past task", "due_date": "2020-01-01T10:00:00Z"},
    )
    assert past_resp.status_code == 422

    create_resp = client.post(
        "/api/v1/todos/",
        json={"title": "Future task", "due_date": "2035-06-15T14:30:00Z"},
    )
    assert create_resp.status_code == 201
