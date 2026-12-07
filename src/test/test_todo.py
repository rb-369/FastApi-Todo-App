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
SRC_DIR = Path(__file__).resolve().parents[1]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

os.environ.setdefault("PROJECT_NAME", "FastAPI Todo App")
os.environ.setdefault("PROJECT_DOMAIN", "localhost")
os.environ.setdefault("USE_SQLITE", "true")

from app.database import Base, get_axentra_db
from app.routers import routers
import modules.V1.TodoManager.models  # noqa: F401  # Register Todo model with Base.metadata


@pytest.fixture()
def client():
    """Create a FastAPI TestClient backed by an isolated in-memory SQLite async DB."""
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


def test_docs_and_openapi_load(client: TestClient):
    docs_resp = client.get("/docs")
    assert docs_resp.status_code == 200

    openapi_resp = client.get("/openapi.json")
    assert openapi_resp.status_code == 200
    paths = openapi_resp.json()["paths"]
    assert "/api/v1/todos/" in paths
    assert "/api/v1/todos/{todo_id}" in paths


def test_create_todo_and_defaults(client: TestClient):
    # Full payload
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
    body = resp.json()
    assert body["status"] == "success"
    assert body["code"] == 201
    data = body["data"]
    assert data["id"] == 1
    assert data["title"] == "Buy groceries"
    assert data["description"] == "Milk, eggs, bread"
    assert data["is_completed"] is False
    assert data["priority"] == "high"
    assert "created_at" in data
    assert "updated_at" in data

    # Minimal payload uses defaults
    min_resp = client.post("/api/v1/todos/", json={"title": "Default todo"})
    assert min_resp.status_code == 201
    min_data = min_resp.json()["data"]
    assert min_data["description"] is None
    assert min_data["is_completed"] is False
    assert min_data["priority"] == "medium"


def test_create_todo_validation_errors(client: TestClient):
    empty_title = client.post("/api/v1/todos/", json={"title": ""})
    assert empty_title.status_code == 422

    bad_priority = client.post(
        "/api/v1/todos/",
        json={"title": "Valid title", "priority": "urgent"},
    )
    assert bad_priority.status_code == 422


def test_list_filter_paginate_and_get_single_todo(client: TestClient):
    client.post("/api/v1/todos/", json={"title": "Task 1", "is_completed": False, "priority": "low"})
    client.post("/api/v1/todos/", json={"title": "Task 2", "is_completed": True, "priority": "high"})
    client.post("/api/v1/todos/", json={"title": "Task 3", "is_completed": False, "priority": "medium"})

    list_resp = client.get("/api/v1/todos/")
    assert list_resp.status_code == 200
    assert len(list_resp.json()["data"]) == 3

    completed_resp = client.get("/api/v1/todos/?is_completed=true")
    assert completed_resp.status_code == 200
    assert [t["title"] for t in completed_resp.json()["data"]] == ["Task 2"]

    incomplete_resp = client.get("/api/v1/todos/?is_completed=false")
    assert incomplete_resp.status_code == 200
    assert [t["title"] for t in incomplete_resp.json()["data"]] == ["Task 1", "Task 3"]

    paginated_resp = client.get("/api/v1/todos/?skip=1&limit=1")
    assert paginated_resp.status_code == 200
    assert [t["title"] for t in paginated_resp.json()["data"]] == ["Task 2"]

    single_resp = client.get("/api/v1/todos/1")
    assert single_resp.status_code == 200
    assert single_resp.json()["data"]["title"] == "Task 1"

    missing_resp = client.get("/api/v1/todos/999")
    assert missing_resp.status_code == 404


def test_put_full_update_todo(client: TestClient):
    create_resp = client.post(
        "/api/v1/todos/",
        json={"title": "Original", "description": "Old desc", "is_completed": False, "priority": "low"},
    )
    todo_id = create_resp.json()["data"]["id"]

    # PUT requires all fields
    incomplete_put = client.put(f"/api/v1/todos/{todo_id}", json={"is_completed": True})
    assert incomplete_put.status_code == 422

    put_payload = {
        "title": "Replaced Title",
        "description": "Replaced desc",
        "is_completed": True,
        "priority": "high",
    }
    put_resp = client.put(f"/api/v1/todos/{todo_id}", json=put_payload)
    assert put_resp.status_code == 200
    data = put_resp.json()["data"]
    assert data["title"] == "Replaced Title"
    assert data["description"] == "Replaced desc"
    assert data["is_completed"] is True
    assert data["priority"] == "high"

    missing_put = client.put("/api/v1/todos/999", json=put_payload)
    assert missing_put.status_code == 404


def test_patch_partial_update_todo(client: TestClient):
    create_resp = client.post(
        "/api/v1/todos/",
        json={
            "title": "Keep Title",
            "description": "Keep Description",
            "is_completed": False,
            "priority": "medium",
        },
    )
    todo_id = create_resp.json()["data"]["id"]

    patch_resp = client.patch(f"/api/v1/todos/{todo_id}", json={"is_completed": True})
    assert patch_resp.status_code == 200
    data = patch_resp.json()["data"]
    assert data["is_completed"] is True
    assert data["title"] == "Keep Title"
    assert data["description"] == "Keep Description"
    assert data["priority"] == "medium"

    patch_title = client.patch(f"/api/v1/todos/{todo_id}", json={"title": "New Title"})
    assert patch_title.status_code == 200
    data2 = patch_title.json()["data"]
    assert data2["title"] == "New Title"
    assert data2["is_completed"] is True
    assert data2["description"] == "Keep Description"

    missing_patch = client.patch("/api/v1/todos/999", json={"is_completed": True})
    assert missing_patch.status_code == 404


def test_delete_todo(client: TestClient):
    create_resp = client.post("/api/v1/todos/", json={"title": "To Delete"})
    todo_id = create_resp.json()["data"]["id"]

    del_resp = client.delete(f"/api/v1/todos/{todo_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["data"] == {"id": todo_id}

    get_after_del = client.get(f"/api/v1/todos/{todo_id}")
    assert get_after_del.status_code == 404

    missing_del = client.delete("/api/v1/todos/999")
    assert missing_del.status_code == 404


def test_due_date_future_accepted_and_past_rejected(client: TestClient):
    # Past deadline rejected on POST
    past_resp = client.post(
        "/api/v1/todos/",
        json={"title": "Past task", "due_date": "2020-01-01T10:00:00Z"},
    )
    assert past_resp.status_code == 422

    # Future deadline accepted on POST
    future_iso = "2035-06-15T14:30:00Z"
    create_resp = client.post(
        "/api/v1/todos/",
        json={"title": "Future task", "due_date": future_iso},
    )
    assert create_resp.status_code == 201
    todo_id = create_resp.json()["data"]["id"]
    assert create_resp.json()["data"]["due_date"] is not None

    # Past deadline rejected on PATCH
    past_patch = client.patch(
        f"/api/v1/todos/{todo_id}",
        json={"due_date": "2020-01-01T10:00:00Z"},
    )
    assert past_patch.status_code == 422

    # Clearing deadline to null via PATCH works
    clear_patch = client.patch(f"/api/v1/todos/{todo_id}", json={"due_date": None})
    assert clear_patch.status_code == 200
    assert clear_patch.json()["data"]["due_date"] is None
