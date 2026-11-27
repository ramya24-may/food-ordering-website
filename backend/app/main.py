import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from .db import engine
from .routes import accounts, menu, commerce, payments, admin

app = FastAPI(title="Curry Leaf Kitchen API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
for module in (accounts, menu, commerce, payments, admin):
    app.include_router(module.router, prefix="/api")
app.mount("/uploads", StaticFiles(directory=admin.uploads), name="uploads")


@app.exception_handler(IntegrityError)
async def conflict(request: Request, error: IntegrityError):
    return JSONResponse(
        status_code=409,
        content={
            "detail": "A matching record already exists or a related record is in use."
        },
    )


@app.get("/api/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok"}
