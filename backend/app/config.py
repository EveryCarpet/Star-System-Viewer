from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
import os


@dataclass(frozen=True)
class Settings:
    app_name: str
    database_path: Path
    cors_origins: tuple[str, ...]
    public_mode: bool = False
    usage_enabled: bool = False
    allowed_hosts: tuple[str, ...] = ("localhost", "127.0.0.1", "testserver")
    api_requests_per_minute: int = 600
    jpl_contact: str = field(default="", repr=False)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    project_root = Path(__file__).resolve().parent.parent
    database_path = Path(
        os.getenv("SOL_SYSTEM_VIEWER_DB_PATH", project_root / "sol_system_viewer.sqlite3")
    )
    raw_origins = os.getenv(
        "SOL_SYSTEM_VIEWER_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )
    cors_origins = tuple(origin.strip() for origin in raw_origins.split(",") if origin.strip())
    public_mode = os.getenv("SSV_PUBLIC_MODE", "0") == "1"
    hosts = tuple(host.strip() for host in os.getenv("SSV_ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(",") if host.strip())
    if public_mode and (not hosts or any("*" in host for host in hosts)):
        raise ValueError("Public mode requires explicit SSV_ALLOWED_HOSTS; wildcards are not allowed.")
    limit = int(os.getenv("SSV_API_REQUESTS_PER_MINUTE", "600"))
    if not 1 <= limit <= 10000:
        raise ValueError("SSV_API_REQUESTS_PER_MINUTE must be between 1 and 10000.")

    return Settings(
        app_name="Sol System Viewer API",
        database_path=database_path,
        cors_origins=cors_origins,
        public_mode=public_mode,
        usage_enabled=os.getenv("SSV_USAGE_ENABLED", "0") == "1",
        allowed_hosts=hosts,
        api_requests_per_minute=limit,
        jpl_contact=os.getenv("SSV_JPL_CONTACT", ""),
    )
