import pytest


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    # No test may read or change the real database, or start yt-dlp; test_enrich turns it back on.
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "default.db"))
    monkeypatch.setenv("DORY_ENRICH", "off")
    # Keys and lists from the real .env must not reach outside services or change results.
    for name in ("TAVILY_API_KEY", "SCOUT_BOARDS", "SCOUT_PLACES", "TELEGRAM_BOT_TOKEN", "TELEGRAM_OWNER_CHAT_ID",
                 "GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "GOOGLE_REFRESH_TOKEN"):
        monkeypatch.setenv(name, "")
