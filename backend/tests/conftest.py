import pytest


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    # No test may read or change the real database, or start yt-dlp; test_enrich turns it back on.
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "default.db"))
    monkeypatch.setenv("DORY_ENRICH", "off")
