from pathlib import Path
import os

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[3]

load_dotenv(BASE_DIR / ".env")

APP_NAME = "Smart Lab"
APP_VERSION = "1.0.0"

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{(BASE_DIR / 'smart_lab.db').as_posix()}"
)

SECRET_KEY = os.getenv("SECRET_KEY", "").strip()

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is missing. Configure it in the root .env file.")

if SECRET_KEY == "development-only-change-before-production":
    raise RuntimeError("Development SECRET_KEY is not allowed.")

if len(SECRET_KEY) < 64:
    raise RuntimeError("SECRET_KEY must be at least 64 characters.")

ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)

if not 5 <= ACCESS_TOKEN_EXPIRE_MINUTES <= 120:
    raise RuntimeError("ACCESS_TOKEN_EXPIRE_MINUTES must be between 5 and 120.")

STORAGE_DIR = BASE_DIR / "storage"
REPORTS_DIR = STORAGE_DIR / "reports"
UPLOADS_DIR = STORAGE_DIR / "uploads"

REPORTS_DIR.mkdir(parents=True, exist_ok=True)
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
