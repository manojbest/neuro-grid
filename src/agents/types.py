from __future__ import annotations

from typing import Literal, TypedDict

Intent = Literal["boq", "unsupported"]


class ClassifierOutput(TypedDict):
    intent: Intent
    confidence: float
    task_id: str | None
