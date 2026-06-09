"""
Language detection and translation loading.

How it works:
  1. Every request can carry a preferred language via:
       - Query param:  ?lang=fa
       - HTTP header:  Accept-Language: fa
  2. `get_language` is a FastAPI dependency that returns the resolved language code.
  3. `get_t` is a FastAPI dependency that returns a ready-to-use translate() callable.
  4. Routes just do: message = t("some_msgid")

To add a new language (e.g. Arabic):
  1. mkdir -p locale/ar/LC_MESSAGES
  2. Copy locale/en/LC_MESSAGES/messages.po to locale/ar/LC_MESSAGES/messages.po
  3. Translate every msgstr value
  4. Run: msgfmt locale/ar/LC_MESSAGES/messages.po -o locale/ar/LC_MESSAGES/messages.mo
  5. Add "ar" to SUPPORTED_LANGUAGES below
"""

import gettext
from pathlib import Path
from typing import Callable

from fastapi import Depends, Query, Request

SUPPORTED_LANGUAGES = {"en", "fa"}
DEFAULT_LANGUAGE = "en"

_LOCALE_DIR = Path(__file__).parent / "locale"
_cache: dict[str, gettext.GNUTranslations] = {}


def _load(lang: str) -> gettext.GNUTranslations:
    if lang not in _cache:
        try:
            t = gettext.translation("messages", localedir=str(_LOCALE_DIR), languages=[lang])
        except FileNotFoundError:
            t = gettext.NullTranslations()
        _cache[lang] = t
    return _cache[lang]


def get_language(
    request: Request,
    lang: str | None = Query(default=None, description="Language code: en | fa"),
) -> str:
    """Dependency — resolves language from query param, then Accept-Language header."""
    if lang and lang in SUPPORTED_LANGUAGES:
        return lang

    accept = request.headers.get("Accept-Language", "")
    for segment in accept.split(","):
        code = segment.strip().split(";")[0].strip()
        # Try full code first (e.g. "fa-IR"), then just prefix (e.g. "fa")
        for candidate in (code.lower(), code[:2].lower()):
            if candidate in SUPPORTED_LANGUAGES:
                return candidate

    return DEFAULT_LANGUAGE


def get_t(lang: str = Depends(get_language)) -> Callable[[str], str]:
    """Dependency — returns a translate(msgid) function for the current request language."""
    return _load(lang).gettext
