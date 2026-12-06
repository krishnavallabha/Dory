import pytest


@pytest.fixture(autouse=True)
def no_real_instagram_requests(monkeypatch):
    # Tests must never start yt-dlp or touch the network; test_enrich turns it back on.
    monkeypatch.setenv("DORY_ENRICH", "off")
