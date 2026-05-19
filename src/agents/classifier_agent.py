from __future__ import annotations

import re
import uuid

from agents.base import Agent
from agents.types import ClassifierOutput, Intent
from config import Settings

_BOQ_PATTERN = re.compile(
    r"\b(boq|bill of quantities|estimate|estimates|brs|contractor)\b",
    re.IGNORECASE,
)


class ClassifierAgent(Agent[str, ClassifierOutput]):
    """Classifies user text into BOQ vs unsupported intent."""

    def __init__(self) -> None:
        self._settings: Settings | None = None

    def init(self, settings: Settings) -> None:
        self._settings = settings

    def run(self, user_input: str) -> ClassifierOutput:
        text = user_input.strip()
        if not text:
            return _result("unsupported", 0.0, None)
        if _BOQ_PATTERN.search(text):
            return _result("boq", 0.9, str(uuid.uuid4()))
        return _result("unsupported", 0.85, None)

    async def arun(self, user_input: str) -> ClassifierOutput:
        return self.run(user_input)


def _result(intent: Intent, confidence: float, task_id: str | None) -> ClassifierOutput:
    return {"intent": intent, "confidence": confidence, "task_id": task_id}
