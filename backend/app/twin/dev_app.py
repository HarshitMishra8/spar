"""Standalone app for working on the Solver Twin before app/main.py is ready.

    cd backend && uvicorn app.twin.dev_app:app --reload --port 8000

The real app mounts the same router in app/main.py.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .router import router

app = FastAPI(title="SPAR Solver Twin (dev)")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)


@app.get("/health")
def health() -> dict:
    return {"ok": True}
