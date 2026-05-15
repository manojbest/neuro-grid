"""Chat API: OpenAI-style payloads, multi-turn via returned ``messages``."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from api.deps import get_chat_service
from core.logging import get_logger
from schemas.chat import ChatRequest, ChatResponse
from services.chat_service import ChatService

log = get_logger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    chat: Annotated[ChatService, Depends(get_chat_service)],
) -> ChatResponse:
    try:
        reply, messages = await chat.chat(body.messages)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception:
        log.exception("chat.invoke_failed")
        raise HTTPException(
            status_code=502,
            detail="The chat model failed to complete the request.",
        ) from None
    return ChatResponse(reply=reply, messages=messages)
