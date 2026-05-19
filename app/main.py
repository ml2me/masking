from fastapi import FastAPI

from app.api.routes import router
from app.config import settings

app = FastAPI(title="ML2ME Masking", version="0.1.0")
app.include_router(router)


@app.get("/")
def root() -> dict[str, str]:
    return {"status": "ok", "service": "ML2ME_masking", "version": settings.version}
