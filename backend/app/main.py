from fastapi import FastAPI
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from app import capture, items

app = FastAPI(title="Dory")
app.include_router(capture.router)
app.include_router(items.router)
# Only local names, so a web page cannot reach the API through DNS rebinding.
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)


@app.get("/health")
def health():
    return {"ok": True}
