"""Request-scoped workflow progress callbacks for SSE streaming."""

from __future__ import annotations

from collections.abc import Callable
from contextvars import ContextVar, Token
from typing import Any

ProgressCallback = Callable[[dict[str, Any]], None]

_progress_callback: ContextVar[ProgressCallback | None] = ContextVar(
    "ba_progress_callback",
    default=None,
)

WORKFLOW_STEPS: tuple[str, ...] = (
    "load_brief",
    "analyst",
    "epic_planner",
    "story_writer",
    "reviewer",
)

STEP_MESSAGES: dict[str, str] = {
    "load_brief": "Loading feature brief...",
    "analyst": "Analyzing feature brief...",
    "epic_planner": "Planning epics...",
    "story_writer": "Writing user stories...",
    "reviewer": "Reviewing and validating work items...",
}


def set_progress_callback(callback: ProgressCallback | None) -> Token[ProgressCallback | None]:
    return _progress_callback.set(callback)


def reset_progress_callback(token: Token[ProgressCallback | None]) -> None:
    _progress_callback.reset(token)


def _progress_pct(step: str, status: str) -> int:
    if step not in WORKFLOW_STEPS:
        return 0
    index = WORKFLOW_STEPS.index(step)
    total = len(WORKFLOW_STEPS)
    if status == "started":
        return int(index / total * 100)
    if status == "failed":
        return int(index / total * 100)
    return int((index + 1) / total * 100)


def emit_progress(step: str, status: str, **meta: Any) -> None:
    callback = _progress_callback.get()
    if callback is None:
        return

    payload: dict[str, Any] = {
        "step": step,
        "status": status,
        "message": STEP_MESSAGES.get(step, step.replace("_", " ").title()),
        "progress_pct": _progress_pct(step, status),
    }
    if meta:
        payload["meta"] = meta
    callback(payload)
