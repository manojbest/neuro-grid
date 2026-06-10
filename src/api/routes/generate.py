from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse

from api.deps import get_generate_service
from core.logging import get_logger
from schemas.generate import GenerateResponse, GenerateType
from services.generate_service import GenerateService

log = get_logger(__name__)

router = APIRouter(tags=["generate"])

_SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}


@router.post("/generate", response_model=GenerateResponse)
async def generate(
    file: Annotated[UploadFile, File(description="Feature brief (.docx only)")],
    service: Annotated[GenerateService, Depends(get_generate_service)],
    type: Annotated[
        GenerateType,
        Query(description="Generation workflow to run."),
    ] = GenerateType.FEATURE_BREAKDOWN,
) -> GenerateResponse:
    content = await file.read()
    filename = file.filename or "brief.docx"

    log.info(
        "generate.request.received",
        filename=filename,
        type=type,
        file_bytes=len(content),
    )

    try:
        return await service.generate(
            filename=filename,
            content=content,
            generate_type=type,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception:
        log.exception("generate.failed", filename=filename)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Generation failed.",
        ) from None


@router.post("/generate/stream")
async def generate_stream(
    file: Annotated[UploadFile, File(description="Feature brief (.docx only)")],
    service: Annotated[GenerateService, Depends(get_generate_service)],
    type: Annotated[
        GenerateType,
        Query(description="Generation workflow to run."),
    ] = GenerateType.FEATURE_BREAKDOWN,
) -> StreamingResponse:
    content = await file.read()
    filename = file.filename or "brief.docx"

    log.info(
        "generate.stream.request.received",
        filename=filename,
        type=type,
        file_bytes=len(content),
    )

    try:
        return StreamingResponse(
            service.generate_stream(
                filename=filename,
                content=content,
                generate_type=type,
            ),
            media_type="text/event-stream",
            headers=_SSE_HEADERS,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception:
        log.exception("generate.stream.failed", filename=filename)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Generation failed.",
        ) from None
