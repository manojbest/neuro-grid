from __future__ import annotations

from typing import TypedDict

from agents.types import Intent


class WorkFlowState(TypedDict, total=False):
    user_input: str
    intent: Intent
    confidence: float
    task_id: str | None
    response: str
