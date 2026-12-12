from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app import config, db, moods

router = APIRouter()


def open_db():
    # One connection per request: SQLite connections must not be shared between threads.
    return db.connect(config.database_path())


@router.get("/api/items")
def list_items(type: str | None = Query(None), q: str | None = Query(None, max_length=200)):
    if type is not None and type not in db.TYPES:
        raise HTTPException(422, "unknown type")
    conn = open_db()
    try:
        return db.list_items(conn, type=type, q=q)
    finally:
        conn.close()


@router.get("/api/items/{item_id}")
def get_item(item_id: int):
    conn = open_db()
    try:
        item = db.get_item(conn, item_id)
    finally:
        conn.close()
    if item is None:
        raise HTTPException(404, "no such item")
    return item


class Mood(BaseModel):
    mood: str


@router.put("/api/items/{item_id}/mood")
def set_mood(item_id: int, body: Mood):
    mood = body.mood.strip().lower()
    if mood not in moods.MOODS:
        raise HTTPException(422, f"mood must be one of: {', '.join(moods.MOODS)}")
    conn = open_db()
    try:
        changed = db.set_mood(conn, item_id, mood)
    finally:
        conn.close()
    if not changed:
        raise HTTPException(404, "no song with that id")
    return {"item_id": item_id, "mood": mood}
