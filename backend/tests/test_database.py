from sqlalchemy import text
from alembic.runtime.migration import MigrationContext

from app.core.database import create_database_engine, normalize_database_url


def test_database_engine_executes_a_query() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1")).scalar_one()
        assert result == 1
    finally:
        engine.dispose()


def test_supabase_pooler_url_uses_psycopg_and_ssl() -> None:
    url = "postgresql://postgres.project:password@aws-0-region.pooler.supabase.com:5432/postgres"
    normalized = normalize_database_url(url)
    assert normalized.startswith("postgresql+psycopg://")
    assert "sslmode=require" in normalized


def test_alembic_migrations_commit_through_external_transaction() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    try:
        with engine.connect() as connection:
            with connection.begin():
                migration_context = MigrationContext.configure(
                    connection,
                    opts={"transaction_per_migration": False},
                )
                with migration_context.begin_transaction():
                    connection.execute(
                        text("CREATE TABLE users (id VARCHAR(36) PRIMARY KEY)")
                    )

        with engine.connect() as connection:
            result = connection.execute(
                text(
                    "SELECT COUNT(*) "
                    "FROM sqlite_master "
                    "WHERE type = 'table' AND name = 'users'"
                )
            ).scalar_one()
        assert result == 1
    finally:
        engine.dispose()