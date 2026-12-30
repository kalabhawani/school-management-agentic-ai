import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env")

# Course material storage
COURSE_MATERIAL_STORAGE_DIR = Path(
    os.getenv(
        "COURSE_MATERIAL_STORAGE_DIR",
        str(PROJECT_ROOT / "private_uploads" / "course_materials"),
    )
).resolve()

# Upload limits (bytes)
COURSE_MATERIAL_PDF_MAX_FILE_SIZE = int(
    os.getenv("COURSE_MATERIAL_PDF_MAX_FILE_SIZE", str(10 * 1024 * 1024))
)

COURSE_MATERIAL_VIDEO_MAX_FILE_SIZE = int(
    os.getenv("COURSE_MATERIAL_VIDEO_MAX_FILE_SIZE", str(200 * 1024 * 1024))
)

COURSE_MATERIAL_MAX_PDFS_PER_FACULTY = int(
    os.getenv("COURSE_MATERIAL_MAX_PDFS_PER_FACULTY", "5")
)

COURSE_MATERIAL_MAX_VIDEOS_PER_FACULTY = int(
    os.getenv("COURSE_MATERIAL_MAX_VIDEOS_PER_FACULTY", "5")
)

COURSE_MATERIAL_MAX_FILES_PER_FACULTY = int(
    os.getenv("COURSE_MATERIAL_MAX_FILES_PER_FACULTY", "10")
)

# Backward-compatible aliases
COURSE_MATERIAL_MAX_PDFS_PER_COURSE = COURSE_MATERIAL_MAX_PDFS_PER_FACULTY
COURSE_MATERIAL_MAX_VIDEOS_PER_COURSE = COURSE_MATERIAL_MAX_VIDEOS_PER_FACULTY
COURSE_MATERIAL_MAX_FILES_PER_COURSE = COURSE_MATERIAL_MAX_FILES_PER_FACULTY

COURSE_MATERIAL_MAX_FILE_SIZE = max(
    COURSE_MATERIAL_PDF_MAX_FILE_SIZE,
    COURSE_MATERIAL_VIDEO_MAX_FILE_SIZE,
)

# Object storage configuration
STORAGE_PROVIDER = os.getenv("STORAGE_PROVIDER", "local").strip().lower()

if STORAGE_PROVIDER not in {"local", "tigris"}:
    raise ValueError(
        "STORAGE_PROVIDER must be either 'local' or 'tigris'"
    )

TIGRIS_ENDPOINT_URL = os.getenv(
    "TIGRIS_ENDPOINT_URL",
    "https://t3.storage.dev",
).rstrip("/")

TIGRIS_REGION = os.getenv("TIGRIS_REGION", "auto")

TIGRIS_BUCKET = os.getenv("TIGRIS_BUCKET", "")

TIGRIS_ACCESS_KEY_ID = os.getenv("TIGRIS_ACCESS_KEY_ID", "")

TIGRIS_SECRET_ACCESS_KEY = os.getenv(
    "TIGRIS_SECRET_ACCESS_KEY",
    "",
)

COURSE_MATERIAL_SIGNED_URL_EXPIRY = int(
    os.getenv("COURSE_MATERIAL_SIGNED_URL_EXPIRY", "300")
)

# Demo storage safety limit: 4.5 GiB
COURSE_MATERIAL_STORAGE_MAX_BYTES = int(
    os.getenv(
        "COURSE_MATERIAL_STORAGE_MAX_BYTES",
        str(int(4.5 * 1024 * 1024 * 1024)),
    )
)

# Application
APP_NAME = os.getenv(
    "APP_NAME",
    "School Management Agentic AI",
)

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434",
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen3:4b",
)

# Database configuration
# DATABASE_URL is optional; individual settings are used as fallback.
DATABASE_URL = os.getenv("DATABASE_URL", "")

DATABASE_USER = os.getenv("DATABASE_USER", "school_admin")
DATABASE_PASSWORD = os.getenv("DATABASE_PASSWORD", "Pass@123")
DATABASE_HOST = os.getenv("DATABASE_HOST", "localhost")
DATABASE_PORT = os.getenv("DATABASE_PORT", "5432")
DATABASE_NAME = os.getenv("DATABASE_NAME", "school_management")

# JWT Authentication Configuration
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")
JWT_ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15")
)

REFRESH_TOKEN_EXPIRE_DAYS = int(
    os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7")
)

COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"