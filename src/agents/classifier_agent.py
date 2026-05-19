from __future__ import annotations

import json
from typing import Any

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from agents.base import Agent
from agents.types import ClassifierOutput, Intent
from config import Settings

# Minimum model confidence required to route to the BOQ pipeline.
_BOQ_CONFIDENCE_THRESHOLD = 0.75

CLASSIFY_PROMPT = """You are an intent classifier for a Bill of Quantities (BOQ) assistant.

Return ONLY valid JSON (no markdown):
{"intent": "boq" or "unsupported", "confidence": 0.0 to 1.0}

## Intent "boq"
Use ONLY when the user wants this assistant to **perform** a BOQ workflow now, such as:
- Generate or build a Bill of Quantities
- Compare a contractor estimate against BRS (Bill of Rate Schedules) for Kandy, Sri Lanka
- Map estimate lines to BRS, calculate variances, or produce BOQ output

The message must express an **action request** (generate, compare, map, build, run, create), not
mere curiosity.

## Intent "unsupported"
Use for everything else, including:
- General knowledge (e.g. "what is Sri Lanka", geography, history)
- Definitions explained for learning (e.g. "what is a BOQ?") without asking to generate one
- Greetings, small talk, weather, coding, unrelated topics
- Vague mentions of construction, Sri Lanka, or BOQ without a clear task request

## Rules
- Keywords alone (Sri Lanka, BOQ, estimate, BRS) do NOT imply "boq".
- When unsure, choose "unsupported" with lower confidence.
- Do not answer the user's question; only classify intent.

## Examples
User: Generate a BOQ from my contractor estimate vs BRS Kandy
{"intent": "boq", "confidence": 0.95}

User: Compare this estimate to BRS and list variances
{"intent": "boq", "confidence": 0.93}

User: What is Sri Lanka?
{"intent": "unsupported", "confidence": 0.99}

User: What is a BOQ?
{"intent": "unsupported", "confidence": 0.92}

User: Hello
{"intent": "unsupported", "confidence": 0.99}
"""


class ClassifierAgent(Agent[str, ClassifierOutput]):
    """Classifies whether the user wants a BOQ workflow (LLM intent, not keywords)."""

    def __init__(self) -> None:
        self._settings: Settings | None = None
        self._llm: BaseChatModel | None = None

    def init(self, settings: Settings) -> None:
        self._settings = settings
        self._llm = None

    def _require_settings(self) -> Settings:
        if self._settings is None:
            raise RuntimeError("call init(settings) before run(user_input)")
        return self._settings

    def _get_llm(self) -> BaseChatModel:
        if self._llm is None:
            settings = self._require_settings()
            self._llm = init_chat_model(settings.chat_model, temperature=0)
        return self._llm

    def run(self, user_input: str) -> ClassifierOutput:
        text = user_input.strip()
        if not text:
            return _result("unsupported", 0.0, None)

        response = self._get_llm().invoke(
            [
                SystemMessage(content=CLASSIFY_PROMPT),
                HumanMessage(content=text),
            ]
        )
        return _parse_llm_response(_message_content(response.content))

    async def arun(self, user_input: str) -> ClassifierOutput:
        text = user_input.strip()
        if not text:
            return _result("unsupported", 0.0, None)

        response = await self._get_llm().ainvoke(
            [
                SystemMessage(content=CLASSIFY_PROMPT),
                HumanMessage(content=text),
            ]
        )
        return _parse_llm_response(_message_content(response.content))


def _message_content(content: str | list[str | dict[str, Any]]) -> str:
    if isinstance(content, str):
        return content.strip()
    return str(content).strip()


def _parse_llm_response(raw: str) -> ClassifierOutput:
    try:
        if "{" in raw:
            raw = raw[raw.index("{") : raw.rindex("}") + 1]
        data = json.loads(raw)
        intent_raw = str(data.get("intent", "unsupported")).lower()
        confidence = float(data.get("confidence", 0.0))
        confidence = max(0.0, min(1.0, confidence))

        intent: Intent = "unsupported"
        if intent_raw == "boq" and confidence >= _BOQ_CONFIDENCE_THRESHOLD:
            intent = "boq"

        task_id: str | None = "boq" if intent == "boq" else None
        return _result(intent, confidence, task_id)
    except (json.JSONDecodeError, TypeError, ValueError):
        return _result("unsupported", 0.0, None)


def _result(intent: Intent, confidence: float, task_id: str | None) -> ClassifierOutput:
    return {"intent": intent, "confidence": confidence, "task_id": task_id}
