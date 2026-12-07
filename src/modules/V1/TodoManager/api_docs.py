todos_handler = {
    "POST": {
        "summary": "Create a Todo",
        "description": (
            "**Create Todo**\n\n"
            "Creates a new todo item.\n\n"
            "**Fields accepted:**\n"
            "- `title` (required, 1-255 chars)\n"
            "- `description` (optional)\n"
            "- `is_completed` (optional, default `false`)\n"
            "- `priority` (optional: `low`, `medium`, `high`; default `medium`)\n"
            "- `due_date` (optional ISO-8601 datetime, must not be in the past)\n\n"
            "**Returns:** The created todo item."
        ),
        "openapi_extra": {
            "requestBody": {
                "content": {
                    "application/json": {
                        "example": {
                            "title": "Write FastAPI tests",
                            "description": "Cover all CRUD endpoints",
                            "is_completed": False,
                            "priority": "high",
                            "due_date": "2030-01-15T18:30:00Z",
                        }
                    }
                }
            }
        },
    },
    "GET_ALL": {
        "summary": "List Todos",
        "description": (
            "**Fetch Todos**\n\n"
            "Returns a paginated list of todos. Supports optional filtering by `is_completed`.\n\n"
            "**Query parameters:**\n"
            "- `skip` (default `0`)\n"
            "- `limit` (default `100`)\n"
            "- `is_completed` (optional boolean)\n"
        ),
        "openapi_extra": {},
    },
    "GET_ONE": {
        "summary": "Get Todo by ID",
        "description": (
            "**Fetch Single Todo**\n\n"
            "Returns a single todo item by its `todo_id`. Returns `404` if not found."
        ),
        "openapi_extra": {},
    },
    "PUT": {
        "summary": "Replace a Todo",
        "description": (
            "**Full Replacement (PUT)**\n\n"
            "Replaces all fields of an existing todo item. All fields must be provided. "
            "Returns `404` if not found."
        ),
        "openapi_extra": {
            "requestBody": {
                "content": {
                    "application/json": {
                        "example": {
                            "title": "Updated Todo Title",
                            "description": "Replaced description",
                            "is_completed": True,
                            "priority": "low",
                            "due_date": "2030-02-01T12:00:00Z",
                        }
                    }
                }
            }
        },
    },
    "PATCH": {
        "summary": "Partially Update a Todo",
        "description": (
            "**Partial Update (PATCH)**\n\n"
            "Updates only the provided fields of an existing todo item (e.g., toggle `is_completed`). "
            "Returns `404` if not found."
        ),
        "openapi_extra": {
            "requestBody": {
                "content": {
                    "application/json": {
                        "example": {
                            "is_completed": True,
                        }
                    }
                }
            }
        },
    },
    "DELETE": {
        "summary": "Delete a Todo",
        "description": (
            "**Delete Todo**\n\n"
            "Deletes an existing todo item by `todo_id`. Returns `404` if not found."
        ),
        "openapi_extra": {},
    },
}
