import logging

from fastapi import APIRouter, HTTPException, status

from app.core.database import check_database_connection
from app.schemas.health import HealthResponse

logger = logging.getLogger(__name__)
router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    try:
        database_connected = check_database_connection()
    except Exception as exc:
        logger.warning("Database health check failed (%s)", type(exc).__name__)
        database_connected = False

    if not database_connected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "degraded", "database": "unavailable"},
        )

    return HealthResponse(status="ok", database="connected")