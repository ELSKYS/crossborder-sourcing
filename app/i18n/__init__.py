from __future__ import annotations

from typing import Any, Callable

from starlette.requests import Request

from app.i18n.translations import LANG_META, TRANSLATIONS

DEFAULT_LANG = "zh"
COOKIE_NAME = "lang"


def supported_langs() -> list[dict[str, str]]:
    return [
        {"code": code, "name": meta["name"], "native": meta["native"]}
        for code, meta in LANG_META.items()
    ]


def resolve_lang(request: Request) -> str:
    q = request.query_params.get("lang")
    if q and q in LANG_META:
        return q
    c = request.cookies.get(COOKIE_NAME)
    if c and c in LANG_META:
        return c
    accept = request.headers.get("accept-language") or ""
    for part in accept.split(","):
        code = part.split(";")[0].strip()
        if not code:
            continue
        lower = code.lower()
        if code in LANG_META:
            return code
        if lower in LANG_META:
            return lower
        if lower.startswith("zh-tw") or lower.startswith("zh-hk") or lower.startswith("zh-hant"):
            return "zh-TW"
        short = lower.split("-")[0]
        if short == "zh":
            return "zh"
        if short in LANG_META:
            return short
    return DEFAULT_LANG


def get_translator(lang: str) -> Callable[..., str]:
    primary = TRANSLATIONS.get(lang) or {}
    fallback_en = TRANSLATIONS.get("en") or {}
    fallback_zh = TRANSLATIONS.get("zh") or {}

    def t(key: str, **kwargs: Any) -> str:
        text = primary.get(key) or fallback_en.get(key) or fallback_zh.get(key) or key
        if kwargs:
            try:
                return text.format(**kwargs)
            except (KeyError, ValueError):
                return text
        return text

    return t


def status_labels_for(lang: str) -> dict[str, str]:
    t = get_translator(lang)
    keys = [
        "pending",
        "reviewing",
        "sourcing",
        "inspecting",
        "reporting",
        "quoted",
        "confirmed",
        "purchasing",
        "shipped",
        "completed",
        "cancelled",
    ]
    return {k: t(f"status.{k}") for k in keys}


def service_options_for(lang: str) -> list[tuple[str, str]]:
    t = get_translator(lang)
    codes = [
        "sourcing",
        "factory_visit",
        "video",
        "sampling",
        "qc",
        "negotiation",
        "purchasing",
        "shipping",
    ]
    return [(c, t(f"service.{c}")) for c in codes]


def html_lang(lang: str) -> str:
    return LANG_META.get(lang, LANG_META[DEFAULT_LANG]).get("html", lang)


def html_dir(lang: str) -> str:
    return LANG_META.get(lang, {}).get("dir", "ltr")
