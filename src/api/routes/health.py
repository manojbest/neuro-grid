from typing import Annotated

from fastapi import APIRouter, Depends

from api.deps import get_app_settings
from config import Settings
from schemas.common import HealthResponse

router = APIRouter(include_in_schema=True)


@router.get("/health", response_model=HealthResponse)
async def liveness(settings: Annotated[Settings, Depends(get_app_settings)]) -> HealthResponse:
    return HealthResponse(status="ok", version=settings.app_version)
