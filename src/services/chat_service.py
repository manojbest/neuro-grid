"""LangGraph tool-calling chat (application / orchestration layer)."""

from __future__ import annotations

from typing import Annotated, Any

from langchain.chat_models import init_chat_model
from langchain_core.messages import BaseMessage
from langchain_core.messages.utils import convert_to_messages, convert_to_openai_messages
from langchain_core.tools import tool
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from typing_extensions import TypedDict

from config import Settings


@tool
def get_stock_price(symbol: str) -> float:
    """Return the current price of a stock given the stock symbol.

    :param symbol: stock symbol
    :return: current price of the stock
    """
    return {
        "MSFT": 200.3,
        "AAPL": 100.4,
        "AMZN": 150.0,
        "RIL": 87.6,
    }.get(symbol, 0.0)


def _last_reply(messages: list[BaseMessage]) -> str:
    last = messages[-1]
    content = last.content
    if isinstance(content, str):
        return content
    return str(content)


class State(TypedDict):
    messages: Annotated[list, add_messages]


def _build_graph(settings: Settings):
    tools = [get_stock_price]
    llm = init_chat_model(settings.chat_model)
    llm_with_tools = llm.bind_tools(tools)

    def chatbot(state: State):
        return {"messages": [llm_with_tools.invoke(state["messages"])]}

    builder = StateGraph(State)
    builder.add_node("chatbot", chatbot)
    builder.add_node("tools", ToolNode(tools))
    builder.add_edge(START, "chatbot")
    builder.add_conditional_edges("chatbot", tools_condition)
    builder.add_edge("tools", "chatbot")
    return builder.compile()


class ChatService:
    """Runs the compiled LangGraph for OpenAI-style chat payloads."""

    def __init__(self, graph: Any) -> None:
        self._graph = graph

    @classmethod
    def from_settings(cls, settings: Settings) -> ChatService:
        return cls(_build_graph(settings))

    def is_ready(self) -> bool:
        return self._graph is not None

    async def chat(self, openai_messages: list[dict[str, Any]]) -> tuple[str, list[dict[str, Any]]]:
        try:
            lc_messages = convert_to_messages(openai_messages)
        except Exception as e:
            raise ValueError(f"invalid messages: {e}") from e
        state = await self._graph.ainvoke({"messages": lc_messages})
        out_messages: list[BaseMessage] = state["messages"]
        reply = _last_reply(out_messages)
        return reply, convert_to_openai_messages(out_messages)
