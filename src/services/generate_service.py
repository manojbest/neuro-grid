"""Feature breakdown generation via the ba_agents multi-agent pipeline."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from pathlib import Path

from ba_agents import run_workflow
from config import Settings
from schemas.generate import (
    Epic,
    FeatureBreakdownResponse,
    GenerateResponse,
    GenerateType,
    UserStory,
    ValidationResult,
)

GenerateHandler = Callable[[str, bytes], Awaitable[GenerateResponse]]


class GenerateService:
    """Runs uploaded feature briefs through the ba_agents workflow."""

    ALLOWED_EXTENSIONS = {".docx"}

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._handlers: dict[GenerateType, GenerateHandler] = {
            GenerateType.FEATURE_BREAKDOWN: self._generate_feature_breakdown,
        }

    async def generate(
        self,
        filename: str,
        content: bytes,
        generate_type: GenerateType,
    ) -> GenerateResponse:
        self._validate_upload(filename, content)

        handler = self._handlers.get(generate_type)
        if handler is None:
            msg = f"Unsupported generate type: {generate_type}"
            raise ValueError(msg)

        return await handler(filename, content)

    async def _generate_feature_breakdown(
        self, filename: str, content: bytes
    ) -> FeatureBreakdownResponse:
        result = await asyncio.to_thread(
            run_workflow,
            feature_brief_path=Path(filename).name,
            feature_brief_bytes=content,
            chat_model=self._settings.chat_model,
            groq_api_key=self._settings.groq_api_key,
        )

        return FeatureBreakdownResponse(
            analysis=result["analysis"],
            epics=[Epic(**epic) for epic in result["epics"]],
            stories=[UserStory(**story) for story in result["stories"]],
            validation=ValidationResult(**result["validation"]),
            output_path="",
            markdown=result["markdown"],
        )

    def _validate_upload(self, filename: str, content: bytes) -> None:
        if not filename.lower().endswith(".docx"):
            msg = "Only .docx feature briefs are supported."
            raise ValueError(msg)
        if not content:
            msg = "Uploaded file is empty."
            raise ValueError(msg)
