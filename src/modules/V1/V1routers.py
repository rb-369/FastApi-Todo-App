# apps/V1/routers.py
from fastapi import APIRouter

from modules.V1.AuthManager.routers import router as auth_manager_router
from modules.V1.TodoManager.routers import router as todo_manager_router

router = APIRouter()

# Attach module routes
router.include_router(auth_manager_router)
router.include_router(todo_manager_router)

# Legacy Example1Manager registration (guarded so missing legacy `apps` package does not block startup)
try:
    from apps.V1.Example1Manager.routers import router as example_manager_router

    router.include_router(example_manager_router, prefix="/example_manager", tags=["example_manager"])
except ImportError:
    pass
