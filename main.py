from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from routers import extractions


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="DocExtract API",
    description="Turns a document (PDF or image) into structured JSON with Google Gemini. "
                "All `/extractions` endpoints need an `X-API-Key` header.",
    version="1.1.0",
    lifespan=lifespan,
)


@app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
def root():
    # Visitors opening the base URL land on the interactive docs
    return RedirectResponse(url="/docs")


@app.get("/health", tags=["health"])
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(status_code=503, content={"status": "error", "database": "unreachable"})
    return {"status": "ok", "database": "ok"}


app.include_router(extractions.router)
