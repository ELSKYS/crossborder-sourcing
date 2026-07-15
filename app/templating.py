from __future__ import annotations

from typing import Any

from fastapi.templating import Jinja2Templates
from starlette.requests import Request
from starlette.responses import HTMLResponse

from app.config import get_settings
from app.i18n import (
    get_translator,
    html_dir,
    html_lang,
    service_options_for,
    status_labels_for,
    supported_langs,
)
from app.models import OrderStatus

templates: Jinja2Templates | None = None


def init_templates(t: Jinja2Templates) -> None:
    global templates
    templates = t
    settings = get_settings()
    t.env.globals["site_name"] = settings.site_name
    t.env.globals["contact_email"] = settings.contact_email
    t.env.globals["contact_whatsapp"] = settings.contact_whatsapp
    t.env.globals["contact_wechat"] = settings.contact_wechat
    t.env.globals["all_statuses"] = [s.value for s in OrderStatus]
    t.env.globals["languages"] = supported_langs()


def render(
    request: Request,
    name: str,
    context: dict[str, Any] | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    assert templates is not None
    settings = get_settings()
    lang = getattr(request.state, "lang", "zh")
    t = getattr(request.state, "t", None) or get_translator(lang)
    ctx: dict[str, Any] = {
        "request": request,
        "lang": lang,
        "t": t,
        "html_lang": html_lang(lang),
        "html_dir": html_dir(lang),
        "status_labels": status_labels_for(lang),
        "service_options": service_options_for(lang),
        "site_tagline": t("home.eyebrow") if lang != "zh" else settings.site_tagline,
    }
    # Prefer translated tagline keys when available
    tag = t("home.eyebrow")
    if lang == "zh":
        ctx["site_tagline"] = settings.site_tagline
    else:
        ctx["site_tagline"] = settings.site_tagline if lang == "zh" else (
            # keep configured brand tagline for zh; for others use a short EN default if custom not set
            settings.site_tagline
        )
    if context:
        ctx.update(context)
    return templates.TemplateResponse(name, ctx, status_code=status_code)


def service_label_map(lang: str) -> dict[str, str]:
    return {code: label for code, label in service_options_for(lang)}
