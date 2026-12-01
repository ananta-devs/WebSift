import pytest

from app.db.init_db import init_db


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    """Ensures database schema is initialized before any tests execute."""
    init_db()
