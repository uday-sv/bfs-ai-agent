from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    google_api_key: str | None
    gemini_model: str
    langsmith_tracing: bool
    langsmith_api_key: str | None
    langsmith_project: str
    max_messages: int


def inject_os_truststore() -> None:
    try:
        import truststore
    except ImportError:
        return
    try:
        truststore.inject_into_ssl()
    except Exception:
        return


def load_settings(secrets: dict[str, str] | None = None) -> Settings:
    load_dotenv(override=False)
    inject_os_truststore()
    secrets = secrets or {}

    def get(name: str, default: str | None = None) -> str | None:
        value = os.getenv(name) or secrets.get(name)
        return value if value else default

    tracing = (get("LANGSMITH_TRACING", "false") or "false").lower() == "true"
    try:
        max_messages = int(get("BFS_MAX_MESSAGES", "20") or "20")
    except ValueError:
        max_messages = 20
    return Settings(
        google_api_key=get("GOOGLE_API_KEY"),
        gemini_model=(
            get("GEMINI_MODEL", "gemini-3.5-flash-lite")
            or "gemini-3.5-flash-lite"
        ),
        langsmith_tracing=tracing,
        langsmith_api_key=get("LANGSMITH_API_KEY"),
        langsmith_project=get("LANGSMITH_PROJECT", "bfs-agent") or "bfs-agent",
        max_messages=max(1, max_messages),
    )


def configure_langsmith(settings: Settings) -> bool:
    enabled = settings.langsmith_tracing and bool(settings.langsmith_api_key)
    os.environ["LANGSMITH_TRACING"] = "true" if enabled else "false"
    if not enabled:
        return False
    os.environ["LANGSMITH_API_KEY"] = settings.langsmith_api_key or ""
    os.environ["LANGSMITH_PROJECT"] = settings.langsmith_project
    return True
