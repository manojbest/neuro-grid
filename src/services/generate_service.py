"""Feature breakdown generation via the multi-agent workflow pipeline."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from pathlib import Path

from config import Settings
from core.logging import get_logger
from disciplines.ba import run_workflow
from schemas.generate import (
    Epic,
    FeatureBreakdownResponse,
    GenerateResponse,
    GenerateType,
    UserStory,
    ValidationResult,
)

GenerateHandler = Callable[[str, bytes], Awaitable[GenerateResponse]]

log = get_logger(__name__)


class GenerateService:
    """Runs uploaded feature briefs through the feature breakdown workflow."""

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
        log.info(
            "generate.workflow.started",
            type=GenerateType.FEATURE_BREAKDOWN,
            filename=filename,
            file_bytes=len(content),
            chat_model=self._settings.chat_model,
        )
        start = time.perf_counter()

        result = await asyncio.to_thread(
            run_workflow,
            feature_brief_path=Path(filename).name,
            feature_brief_bytes=content,
            chat_model=self._settings.chat_model,
            groq_api_key=self._settings.groq_api_key,
        )

        response = FeatureBreakdownResponse(
            analysis=result["analysis"],
            epics=[Epic(**epic) for epic in result["epics"]],
            stories=[UserStory(**story) for story in result["stories"]],
            validation=ValidationResult(**result["validation"]),
            output_path="",
            markdown=result["markdown"],
        )
        validation = result["validation"]
        log.info(
            "generate.workflow.completed",
            type=GenerateType.FEATURE_BREAKDOWN,
            filename=filename,
            duration_ms=round((time.perf_counter() - start) * 1000, 2),
            epic_count=len(response.epics),
            story_count=len(response.stories),
            valid=validation.get("valid"),
            issue_count=len(validation.get("issues", [])),
        )
        return response

    def _validate_upload(self, filename: str, content: bytes) -> None:
        if not filename.lower().endswith(".docx"):
            msg = "Only .docx feature briefs are supported."
            raise ValueError(msg)
        if not content:
            msg = "Uploaded file is empty."
            raise ValueError(msg)
