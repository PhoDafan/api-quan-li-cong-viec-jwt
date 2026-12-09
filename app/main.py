from contextlib import asynccontextmanager

from fastapi import FastAPI

import app.models  # noqa: F401  # đăng ký bảng users, tasks với Base
from app.config import settings
from app.database import Base, engine
from app.routers.auth import router as auth_router
from app.routers.tasks import router as tasks_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.include_router(auth_router)
app.include_router(tasks_router)
