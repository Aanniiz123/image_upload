import os

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.database import get_db
from app.router.auth import router as auth_router
from app.router.image_upload import router as image_router


DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://imageuploadfrontend.vercel.app",
    "https://image-upload-frontend-green.vercel.app",
]


def _cors_origins() -> list[str]:
    extra = [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "").split(",")
        if origin.strip()
    ]
    origins: list[str] = []
    for origin in [*DEFAULT_CORS_ORIGINS, *extra]:
        if origin not in origins:
            origins.append(origin)
    return origins


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(image_router)

@app.get("/")
def health_check():
    return {"status": "ok"}

@app.get("/db")
async def test_db_connection(db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(text("SELECT 1"))
        return {"status": "Database connection successful"}
    except Exception as e:
        return {"status": "Database connection failed", "error": str(e)}