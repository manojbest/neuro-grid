from __future__ import annotations

from typing import Annotated, NotRequired

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


class WorkflowState(TypedDict):
    feature_brief_path: str
    feature_brief_bytes: NotRequired[bytes]
    feature_brief_text: str
    analysis: str
    validation: dict
    messages: Annotated[list[BaseMessage], add_messages]
