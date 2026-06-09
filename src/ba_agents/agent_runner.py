"""Custom ReAct-style agent loop optimized for Ollama tool calling."""

from __future__ import annotations

from typing import Sequence

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool


def run_tool_agent(
    llm: BaseChatModel,
    tools: Sequence[BaseTool],
    system_prompt: str,
    user_prompt: str,
    max_iterations: int = 8,
) -> tuple[str, list[BaseMessage]]:
    """Run a tool-calling agent loop until the model stops calling tools."""
    tool_map = {tool.name: tool for tool in tools}
    llm_with_tools = llm.bind_tools(list(tools))

    messages: list[BaseMessage] = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]

    for _ in range(max_iterations):
        response = llm_with_tools.invoke(messages)
        messages.append(response)

        if not response.tool_calls:
            return str(response.content or ""), messages

        for tool_call in response.tool_calls:
            tool = tool_map.get(tool_call["name"])
            if tool is None:
                observation = f"Unknown tool: {tool_call['name']}"
            else:
                try:
                    observation = str(tool.invoke(tool_call["args"]))
                except Exception as exc:  # noqa: BLE001
                    observation = f"Tool error: {exc}"

            messages.append(
                ToolMessage(
                    content=observation,
                    tool_call_id=tool_call["id"],
                )
            )

    return str(messages[-1].content or ""), messages
