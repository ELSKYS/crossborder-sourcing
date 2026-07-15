from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.auth import ensure_admin_exists
from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.db_migrate import ensure_schema
from app.models import SERVICE_LABELS, SERVICE_OPTIONS, STATUS_LABELS, OrderStatus
from app.routers import admin, public

BASE_DIR = Path(__file__).resolve().parent
settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    ensure_schema(engine)
    db = SessionLocal()
    try:
        ensure_admin_exists(db)
    finally:
        db.close()
    yield


app = FastAPI(title=settings.site_name, lifespan=lifespan)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
templates.env.globals["site_name"] = settings.site_name
templates.env.globals["site_tagline"] = settings.site_tagline
templates.env.globals["contact_email"] = settings.contact_email
templates.env.globals["contact_whatsapp"] = settings.contact_whatsapp
templates.env.globals["contact_wechat"] = settings.contact_wechat
templates.env.globals["status_labels"] = {s.value: label for s, label in STATUS_LABELS.items()}
templates.env.globals["all_statuses"] = [s.value for s in OrderStatus]
templates.env.globals["service_options"] = SERVICE_OPTIONS
templates.env.globals["service_labels"] = SERVICE_LABELS

public.templates = templates
admin.templates = templates

app.include_router(public.router)
app.include_router(admin.router)


@app.get("/health")
async def health():
    return JSONResponse({"status": "ok", "service": settings.site_name})


@app.exception_handler(404)
async def not_found(request: Request, _exc):
    if request.url.path.startswith("/api"):
        return JSONResponse({"detail": "Not found"}, status_code=404)
    return templates.TemplateResponse(
        "404.html",
        {"request": request},
        status_code=404,
    )
