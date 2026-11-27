
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import declarative_base, sessionmaker


# Locate backend directory
BACKEND_DIR = Path(__file__).resolve().parent.parent

# Load the normal local .env file if available
load_dotenv(BACKEND_DIR / ".env")

# Identify the active environment
APP_ENV = os.getenv("APP_ENV", "development").lower()

ENV_FILES = {
    "development": ".env.development",
    "production": ".env.production",
}

if APP_ENV not in ENV_FILES:
    raise RuntimeError(
        "APP_ENV must be either 'development' or 'production'"
    )

ENV_FILE = BACKEND_DIR / ENV_FILES[APP_ENV]

# Load environment-specific file if it exists.
# Development values override the base .env values.
# Production environment variables supplied by Render take priority.
if ENV_FILE.exists():
    load_dotenv(
        ENV_FILE,
        override=(APP_ENV == "development")
    )
elif APP_ENV == "development":
    raise RuntimeError(
        f"Development environment file not found: {ENV_FILE}"
    )


# Read database configuration
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")


# Validate configuration
required_settings = {
    "DB_NAME": DB_NAME,
    "DB_USER": DB_USER,
    "DB_PASSWORD": DB_PASSWORD,
}

missing_settings = [
    key for key, value in required_settings.items()
    if not value
]

if missing_settings:
    raise RuntimeError(
        "Missing database settings: " + ", ".join(missing_settings)
    )


# Build PostgreSQL connection URL safely
DATABASE_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=int(DB_PORT),
    database=DB_NAME,
)


# Create database engine
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
)


# Create database sessions
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


# Base class for database models
Base = declarative_base()


# Database dependency for FastAPI
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
