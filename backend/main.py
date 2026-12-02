from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.models import CancelResponse, Participant, ParticipantCreate, SummaryResponse
from backend.services import (
    add_participant,
    cancel_participant,
    compute_summary,
    get_participants,
    sync_sources_to_db,
)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Jalankan inisialisasi tabel SQLite & sinkronisasi data cabang saat server start
    sync_sources_to_db()
    yield


app = FastAPI(
    title="Event Analytics Dashboard API",
    description="Live Coding Starter Pack — Fullstack Intern Test (FastAPI + SQLite)",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS diaktifkan agar tetap bisa diakses jika kamu ingin memakai framework FE terpisah (Vue/React/Vite)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/participants", response_model=List[Participant])
def list_participants(
    gender: Optional[str] = Query(default=None, description="Filter by Male, Female, or Unknown"),
    search: Optional[str] = Query(default=None, description="Search by name or email"),
    sort_by: str = Query(default="registered_at", description="Sort column: name, city, registered_at, status"),
    order: str = Query(default="asc", description="Sort direction: asc or desc"),
):
    """
    TODO (Use Case 1):
    Pastikan jika `sort_by` atau `order` tidak valid, endpoint mengembalikan HTTP 400.
    """
    return get_participants(gender=gender, search=search, sort_by=sort_by, order=order)


@app.get("/api/summary", response_model=SummaryResponse)
def get_summary():
    return compute_summary()


@app.post(
    "/api/participants",
    response_model=Participant,
    status_code=status.HTTP_201_CREATED,
)
def create_participant(payload: ParticipantCreate):
    """
    TODO (Use Case 3):
    Hubungkan dengan `add_participant` dan tangani HTTP 400 (validasi/kuota) & 409 (duplikat).
    """
    try:
        return add_participant(payload.model_dump())
    except NotImplementedError as exc:
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=str(exc))


@app.delete("/api/participants/{email}", response_model=CancelResponse)
def delete_participant(email: str):
    """
    TODO (Use Case 3):
    Hubungkan dengan `cancel_participant` dan tangani HTTP 404 (tidak ditemukan) & 400 (sudah attended).
    """
    try:
        return cancel_participant(email)
    except NotImplementedError as exc:
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=str(exc))


# Serve Frontend (Vanilla HTML/CSS/JS) di http://127.0.0.1:8000/
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/", include_in_schema=False)
def serve_frontend():
    return FileResponse(FRONTEND_DIR / "index.html")
