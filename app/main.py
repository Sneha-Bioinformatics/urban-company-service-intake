
from datetime import datetime, timezone, timedelta
from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app.database import engine, Base, get_db
from app.models import ServiceRequest

from app.schemas import (
    RequestCreate,
    RequestResponse,
    RequestListResponse,
    RequestUpdate,
    TriageRequest,
    TriageResponse,
)

from app.triage import triage_message


# --------------------------------------------------
# 1. Create FastAPI application
# --------------------------------------------------

app = FastAPI(
    title="Urban Company Service Request API",
    description="Customer service request intake system",
    version="1.0.0"
)


# --------------------------------------------------
# 2. Duplicate detection configuration
# --------------------------------------------------

# The observed duplicate-gap P95 is 54 minutes.
# We use a 60-minute window to cover that interval
# with a small buffer.
DUPLICATE_WINDOW_MINUTES = 60


# --------------------------------------------------
# 3. Frontend static files
# --------------------------------------------------

STATIC_DIR = Path(__file__).resolve().parent / "static"

app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static"
)


# --------------------------------------------------
# 4. Create database tables at startup
# --------------------------------------------------

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)


# --------------------------------------------------
# 5. Normalise customer messages
# --------------------------------------------------

def normalise(message: str) -> str:
    return " ".join(message.lower().split())


# --------------------------------------------------
# 6. Check duplicate time window
# --------------------------------------------------

def within_window(
    first_time: datetime,
    second_time: datetime,
    minutes: int = DUPLICATE_WINDOW_MINUTES
) -> bool:

    return abs(
        first_time - second_time
    ) <= timedelta(minutes=minutes)


# --------------------------------------------------
# 7. Serve frontend
# --------------------------------------------------

@app.get("/", include_in_schema=False)
def home():
    index_file = STATIC_DIR / "index.html"

    if not index_file.is_file():
        raise HTTPException(
            status_code=500,
            detail="frontend_not_found"
        )

    return FileResponse(index_file)


# --------------------------------------------------
# 8. Health check
# --------------------------------------------------

@app.get("/health")
def health_check():
    return {"status": "ok"}


# --------------------------------------------------
# 9. Create a service request
# --------------------------------------------------

@app.post(
    "/requests",
    response_model=RequestResponse,
    status_code=201
)
def create_request(
    request: RequestCreate,
    db: Session = Depends(get_db)
):

    created_at = request.created_at

    if created_at is None:
        created_at = datetime.now(
            timezone.utc
        ).replace(tzinfo=None)

    existing_requests = (
        db.query(ServiceRequest)
        .filter(
            ServiceRequest.customer_id == request.customer_id
        )
        .all()
    )

    for existing in existing_requests:

        same_message = (
            normalise(existing.message)
            == normalise(request.message)
        )

        same_time = within_window(
            existing.created_at,
            created_at
        )

        if same_message and same_time:
            raise HTTPException(
                status_code=400,
                detail="duplicate_request"
            )

    new_request = ServiceRequest(
        customer_id=request.customer_id,
        message=request.message,
        pin_code=request.pin_code,
        status="open",
        created_at=created_at,
        category=None,
        priority=None,
        draft_reply=None
    )

    try:
        db.add(new_request)
        db.commit()
        db.refresh(new_request)

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="request_creation_failed"
        )

    return new_request


# --------------------------------------------------
# 10. List service requests with pagination
# --------------------------------------------------

@app.get(
    "/requests",
    response_model=RequestListResponse
)
def list_requests(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db)
):

    total = db.query(ServiceRequest).count()

    requests = (
        db.query(ServiceRequest)
        .order_by(
            ServiceRequest.created_at.desc(),
            ServiceRequest.id.desc()
        )
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "total": total,
        "items": requests
    }


# --------------------------------------------------
# 11. Retrieve one service request
# --------------------------------------------------

@app.get(
    "/requests/{request_id}",
    response_model=RequestResponse
)
def get_request(
    request_id: int,
    db: Session = Depends(get_db)
):

    request = (
        db.query(ServiceRequest)
        .filter(
            ServiceRequest.id == request_id
        )
        .first()
    )

    if request is None:
        raise HTTPException(
            status_code=404,
            detail="request_not_found"
        )

    return request


# --------------------------------------------------
# 12. Update a service request
# --------------------------------------------------

@app.put(
    "/requests/{request_id}",
    response_model=RequestResponse
)
def update_request(
    request_id: int,
    update_data: RequestUpdate,
    db: Session = Depends(get_db)
):

    request = (
        db.query(ServiceRequest)
        .filter(
            ServiceRequest.id == request_id
        )
        .first()
    )

    if request is None:
        raise HTTPException(
            status_code=404,
            detail="request_not_found"
        )

    # A completed request cannot be reopened.
    if (
        request.status == "done"
        and update_data.status in {"open", "in_progress"}
    ):
        raise HTTPException(
            status_code=400,
            detail="invalid_transition"
        )

    # Get fields supplied by the user.
    updates = update_data.model_dump(
        exclude_unset=True
    )

    # Explicit null values for optional fields must
    # preserve the existing database values.
    for field, value in updates.items():

        if field == "status":
            setattr(request, field, value)

        elif value is not None:
            setattr(request, field, value)

    try:
        db.commit()
        db.refresh(request)

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="request_update_failed"
        )

    return request


# --------------------------------------------------
# 13. AI triage endpoint
# --------------------------------------------------

@app.post(
    "/triage",
    response_model=TriageResponse
)
def triage_request(
    request: TriageRequest
):

    try:
        result = triage_message(request.message)

        return result

    except Exception:
        # Do not expose API keys, provider responses,
        # or internal error details to the client.
        raise HTTPException(
            status_code=500,
            detail="llm_error"
        )
