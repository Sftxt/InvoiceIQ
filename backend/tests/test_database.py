from sqlalchemy import text

from app.core.database import create_database_engine


def test_database_engine_executes_a_query() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1")).scalar_one()
        assert result == 1
    finally:
        engine.dispose()