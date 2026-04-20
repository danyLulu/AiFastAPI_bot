from fastapi import FastAPI

from app.api.endpoints import router
from app.config import get_settings
from app.utils import init_db

settings = get_settings()

app = FastAPI(title=settings.app_name, version="1.0.0")
app.include_router(router)


@app.on_event("startup")
def startup() -> None:
    init_db()
