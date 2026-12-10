import secrets

from fastapi import APIRouter, Depends, Header, HTTPException, Response
from pydantic import BaseModel, Field

from app import config, db, settings
from app.urls import clean_url

router = APIRouter()


def require_token(authorization: str = Header("")):
    expected = config.get("CAPTURE_TOKEN")
    scheme, _, given = authorization.partition(" ")
    # An empty CAPTURE_TOKEN refuses everything, so a fresh install is never open.
    if (
        not expected
        or scheme.lower() != "bearer"
        or not secrets.compare_digest(given.strip().encode(), expected.encode())
    ):
        raise HTTPException(401, "wrong or missing token")


class Capture(BaseModel):
    url: str = Field(max_length=2000)
    caption: str = Field("", max_length=5000)
    creator: str = Field("", max_length=200)


# The token is checked as a dependency, so a caller without it learns nothing from body errors.
@router.post("/api/capture", dependencies=[Depends(require_token)])
def capture(body: Capture, response: Response):
    try:
        url = clean_url(body.url)
    except ValueError as error:
        raise HTTPException(422, str(error))
    # One connection per request: SQLite connections must not be shared between threads.
    conn = db.connect(config.database_path())
    try:
        item_id, created = db.save_item(
            conn, url, "extension", body.caption.strip(), body.creator.strip()
        )
    finally:
        conn.close()
    response.status_code = 201 if created else 200
    return {"id": item_id, "created": created}


@router.get("/api/keywords", dependencies=[Depends(require_token)])
def keywords():
    """What the extension matches captions against. Nothing else from the profile leaves the backend."""
    conn = db.connect(config.database_path())
    try:
        current = settings.load(conn)
    finally:
        conn.close()
    words = current["keywords"] + [i for i in current["interests"] if i.lower() not in {k.lower() for k in current["keywords"]}]
    return {"auto_match": current["auto_match"], "keywords": words}
