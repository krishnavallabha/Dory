from fastapi import APIRouter, HTTPException

from app import settings
from app.items import open_db

router = APIRouter()


@router.get("/api/settings")
def read_settings():
    conn = open_db()
    try:
        return settings.describe(conn)
    finally:
        conn.close()


@router.put("/api/settings")
def write_settings(body: settings.Settings):
    conn = open_db()
    try:
        settings.save(conn, body)
        return settings.describe(conn)
    except ValueError as error:
        raise HTTPException(422, str(error))
    finally:
        conn.close()
