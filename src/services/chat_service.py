"""Chat API service backed by the main workflow graph."""

from __future__ import annotations

from typing import Any

from config import Settings
from graphs.main import WorkflowGraph


def _extract_user_input(openai_messages: list[dict[str, Any]]) -> str:
    for message in reversed(openai_messages):
        if message.get("role") == "user":
            content = message.get("content", "")
            return content if isinstance(content, str) else str(content)
    last = openai_messages[-1]
    content = last.get("content", "")
    return content if isinstance(content, str) else str(content)


class ChatService:
    """Runs the main workflow for OpenAI-style chat payloads."""

    def __init__(self, workflow: WorkflowGraph) -> None:
        self._workflow = workflow

    @classmethod
    def from_settings(cls, settings: Settings) -> ChatService:
        workflow = WorkflowGraph()
        workflow.init(settings)
        return cls(workflow)

    def is_ready(self) -> bool:
        return self._workflow is not None

    async def chat(self, openai_messages: list[dict[str, Any]]) -> tuple[str, list[dict[str, Any]]]:
        if not openai_messages:
            raise ValueError("invalid messages: at least one message is required")

        user_input = _extract_user_input(openai_messages)
        if not user_input.strip():
            raise ValueError("invalid messages: user message content is empty")

        state = self._workflow.run_user_input(user_input)
        reply = state.get("response", "")
        out_messages = [*openai_messages, {"role": "assistant", "content": reply}]
        return reply, out_messages
