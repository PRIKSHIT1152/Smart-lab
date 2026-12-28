from logging.config import fileConfig
from pathlib import Path
import sys

from alembic import context

# Add backend directory to Python import path.
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import DATABASE_URL
from app.database import Base, engine
import app.models  # Load all registered SQLAlchemy models.

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Use the application's configured database URL.
config.set_main_option("sqlalchemy.url", DATABASE_URL.replace("%", "%%"))

# Detect all registered Smart Lab models.
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            render_as_batch=connection.dialect.name == "sqlite",
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
