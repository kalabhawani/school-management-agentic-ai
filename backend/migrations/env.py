import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Load the base environment first.
load_dotenv(PROJECT_ROOT / ".env")

# Override with production settings when applicable.
if os.getenv("APP_ENV") == "production":
    load_dotenv(PROJECT_ROOT / ".env.production", override=True)

from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from app.database import models  # noqa: F401
from app.database.connection import Base
from app.database.connection import engine as local_engine

config = context.config
target_metadata = Base.metadata

if os.getenv("APP_ENV") == "production":
    database_url = os.getenv("DIRECT_DATABASE_URL")

    if not database_url:
        raise RuntimeError(
            "DIRECT_DATABASE_URL is required for production migrations"
        )

    url = make_url(database_url)

    if url.drivername in ("postgres", "postgresql") or url.drivername == "postgresql+psycopg2":
        url = url.set(drivername="postgresql+psycopg")

    migration_engine = create_engine(url)
else:
    migration_engine = local_engine


def run_migrations_offline():
    context.configure(
        url=migration_engine.url.render_as_string(
            hide_password=False
        ),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    with migration_engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


try:
    if context.is_offline_mode():
        run_migrations_offline()
    else:
        run_migrations_online()
finally:
    if migration_engine is not local_engine:
        migration_engine.dispose()
