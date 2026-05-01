"""Runtime configuration for SysDesign Forge.

Relative ``SYSDESIGN_DB_PATH`` values are resolved under the ``system_design``
directory (the folder that contains ``app.py``), e.g. ``sysdesign.db`` →
``<system_design>/sysdesign.db``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

from sysdesign_forge.ui.i18n import normalize_locale


load_dotenv()

# Directory containing app.py (parent of the sysdesign_forge package).
_FORGE_APP_ROOT = Path(__file__).resolve().parent.parent


def _resolve_database_path(raw: str) -> str:
    """Resolve relative DB paths against the app root so cwd does not move the file."""
    path = Path((raw or "").strip() or "sysdesign.db")
    if path.is_absolute():
        return path.resolve().as_posix()
    return (_FORGE_APP_ROOT / path).resolve().as_posix()


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables."""

    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    database_path: str = "sysdesign.db"
    request_timeout_seconds: int = 60
    max_history_items: int = 25
    temperature: float = 0.2
    default_locale: str = "en"


def _to_int(value: str, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _to_float(value: str, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Build and cache validated settings."""
    return Settings(
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        database_path=_resolve_database_path(
            os.getenv("SYSDESIGN_DB_PATH") or "sysdesign.db",
        ),
        request_timeout_seconds=_to_int(
            os.getenv("OPENAI_TIMEOUT_SECONDS", "60"),
            default=60,
        ),
        max_history_items=_to_int(
            os.getenv("SYSDESIGN_MAX_HISTORY", "25"),
            default=25,
        ),
        temperature=_to_float(
            os.getenv("OPENAI_TEMPERATURE", "0.2"),
            default=0.2,
        ),
        default_locale=normalize_locale(os.getenv("SYSDESIGN_LOCALE", "en")),
    )

