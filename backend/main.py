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
    sync_sources_to_db()
    yield


app = FastAPI(
    title="Event Analytics Dashboard API",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/participants", response_model=List[Participant])
def list_participants(
    gender: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    sort_by: str = Query(default="registered_at"),
    order: str = Query(default="asc"),
):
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
    try:
        return add_participant(payload.model_dump())
    except NotImplementedError as exc:
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=str(exc))


@app.delete("/api/participants/{email}", response_model=CancelResponse)
def delete_participant(email: str):
    try:
        return cancel_participant(email)
    except NotImplementedError as exc:
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=str(exc))


app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/", include_in_schema=False)
def serve_frontend():
    return FileResponse(FRONTEND_DIR / "index.html")
