import pytest


@pytest.fixture(autouse=True)
def own_database(tmp_path, monkeypatch):
    # No test may read or change the real database or its saved settings.
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "default.db"))
