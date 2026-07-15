from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.auth import ensure_admin_exists
from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.db_migrate import ensure_schema
from app.i18n import COOKIE_NAME, get_translator, resolve_lang
from app.i18n.translations import LANG_META
from app.routers import admin, public
from app.templating import init_templates, render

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
jinja = Jinja2Templates(directory=str(BASE_DIR / "templates"))
init_templates(jinja)
public.templates = jinja
admin.templates = jinja


@app.middleware("http")
async def locale_middleware(request: Request, call_next):
    lang = resolve_lang(request)
    request.state.lang = lang
    request.state.t = get_translator(lang)
    response = await call_next(request)
    qlang = request.query_params.get("lang")
    if qlang and qlang in LANG_META:
        response.set_cookie(
            COOKIE_NAME,
            qlang,
            max_age=60 * 60 * 24 * 365,
            httponly=False,
            samesite="lax",
        )
    return response


@app.get("/set-lang")
async def set_lang(lang: str = "zh", next: str = "/"):
    if lang not in LANG_META:
        lang = "zh"
    path = next or "/"
    parsed = urlparse(path)
    if parsed.scheme or parsed.netloc:
        path = "/"
    if not path.startswith("/"):
        path = "/"
    response = RedirectResponse(url=path, status_code=303)
    response.set_cookie(
        COOKIE_NAME,
        lang,
        max_age=60 * 60 * 24 * 365,
        httponly=False,
        samesite="lax",
    )
    return response


app.include_router(public.router)
app.include_router(admin.router)


@app.get("/health")
async def health():
    return JSONResponse({"status": "ok", "service": settings.site_name})


@app.exception_handler(404)
async def not_found(request: Request, _exc):
    if request.url.path.startswith("/api"):
        return JSONResponse({"detail": "Not found"}, status_code=404)
    return render(request, "404.html", status_code=404)
