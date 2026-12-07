import asyncio
import os
import sys
import logging

if sys.platform != "win32":
    import uvloop
    asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from sqlalchemy import text

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from sqlalchemy import text
from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from sqlalchemy import text
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.status import HTTP_500_INTERNAL_SERVER_ERROR
from prometheus_fastapi_instrumentator import Instrumentator

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.settings import get_settings
from app.database import Base, db_engine
from app.utility import exception_handler, ApiResponse
from app.project_schemas import APIResponse
from app.cron import start_scheduler
from app.routers import routers
import modules.V1.AuthManager.models  # noqa: F401  # Register User model metadata
import modules.V1.TodoManager.models  # noqa: F401  # Register Todo model metadata

settings = get_settings()

# ------------------------------------------------ FastAPI App ----------------------------------------------
app = FastAPI(
    title=settings.app.project_name,
    description=getattr(settings.app, "project_description", ""),
    version=settings.app.api_version,
    docs_url="/docs",
    redoc_url="/redoc",
)

# --------------------------------------------- Prometheus Metrics ------------------------------------------
Instrumentator().instrument(app).expose(app, include_in_schema=False)

# ------------------------------------------------ Middleware -----------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors.allowed_origins,
    allow_methods=settings.cors.allowed_methods,
    allow_headers=settings.cors.allowed_headers,
    allow_credentials=True,
)

# ----------------------------------------- Global Exception Handler ----------------------------------------
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    tb = await exception_handler(exc, request)
    response = APIResponse.error(message="Internal Server Error", code=HTTP_500_INTERNAL_SERVER_ERROR)
    response.data = {"traceback": tb}
    return ApiResponse(content=response.dict())

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    response = APIResponse.error(message=exc.detail, code=exc.status_code)
    return ApiResponse(content=response.dict())

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    response = APIResponse.error(message="Validation Error", code=422)
    response.data = {"errors": jsonable_encoder(exc.errors())}
    return ApiResponse(content=response.model_dump(), status_code=422)

# -------------------------------------------------- Base Routes -------------------------------------------------
@app.get("/", tags=["root"])
async def read_root():
    return {"message": "Hello, Xircls!"}

@app.get("/health", tags=["monitoring"])
async def health_check():
    return {"status": "ok"}

# ------------------------------------------------- Routers -------------------------------------------------
routers(app)

# --------------------------------------------- Lifespan Events ---------------------------------------------
@app.on_event("startup")
async def on_startup():
    async with db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        if settings.db.use_sqlite:
            cols = (await conn.execute(text("PRAGMA table_info(todos)"))).fetchall()
            col_names = {col[1] for col in cols}
            if "due_date" not in col_names:
                await conn.execute(text("ALTER TABLE todos ADD COLUMN due_date DATETIME"))
            if "user_id" not in col_names:
                await conn.execute(text("ALTER TABLE todos ADD COLUMN user_id INTEGER"))
    start_scheduler()
    print("🟢 App is starting up...")

@app.on_event("shutdown")
async def on_shutdown():
    print("🔴 App is shutting down...")
