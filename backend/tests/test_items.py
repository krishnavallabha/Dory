import pytest
from fastapi.testclient import TestClient

from app import db
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    path = str(tmp_path / "test.db")
    monkeypatch.setenv("DATABASE_PATH", path)
    conn = db.connect(path)
    a, _ = db.save_item(conn, "https://example.com/a", "extension", "Python internship", "acme")
    b, _ = db.save_item(conn, "https://example.com/b", "extension", "Hackathon in May", "devs")
    db.save_item(conn, "https://example.com/b", "telegram", "")
    db.set_type(conn, a, "job")
    conn.close()
    return TestClient(app)


def test_list_all_newest_first(client):
    assert [i["url"] for i in client.get("/api/items").json()] == [
        "https://example.com/b",
        "https://example.com/a",
    ]


def test_filter_by_type(client):
    items = client.get("/api/items", params={"type": "job"}).json()
    assert [i["url"] for i in items] == ["https://example.com/a"]


def test_unknown_type_rejected(client):
    assert client.get("/api/items", params={"type": "nope"}).status_code == 422


def test_search(client):
    items = client.get("/api/items", params={"q": "PYTHON"}).json()
    assert [i["url"] for i in items] == ["https://example.com/a"]
    assert client.get("/api/items", params={"q": "zzz"}).json() == []


def test_search_text_is_data_not_sql(client):
    assert client.get("/api/items", params={"q": "' OR 1=1 --"}).json() == []


def test_one_item_with_sources(client):
    items = client.get("/api/items", params={"q": "hackathon"}).json()
    item = client.get(f"/api/items/{items[0]['id']}").json()
    assert [s["kind"] for s in item["sources"]] == ["extension", "telegram"]


def test_missing_item_is_404(client):
    assert client.get("/api/items/999").status_code == 404
    assert client.get("/api/items/abc").status_code == 422
