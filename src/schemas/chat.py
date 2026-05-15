from typing import Any

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """OpenAI-style messages (user / assistant / tool)."""

    messages: list[dict[str, Any]] = Field(
        ...,
        min_length=1,
        description="Chat history, e.g. [{'role': 'user', 'content': '...'}]",
    )


class ChatResponse(BaseModel):
    reply: str
    messages: list[dict[str, Any]]
