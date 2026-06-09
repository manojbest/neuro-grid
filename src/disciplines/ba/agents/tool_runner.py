"""Custom ReAct-style agent loop optimized for Ollama tool calling."""

from __future__ import annotations

import time
from collections.abc import Sequence

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool

from core.logging import get_logger

log = get_logger(__name__)


def run_tool_agent(
    llm: BaseChatModel,
    tools: Sequence[BaseTool],
    system_prompt: str,
    user_prompt: str,
    max_iterations: int = 8,
    agent_name: str = "agent",
) -> tuple[str, list[BaseMessage]]:
    """Run a tool-calling agent loop until the model stops calling tools."""
    tool_map = {tool.name: tool for tool in tools}
    llm_with_tools = llm.bind_tools(list(tools))

    messages: list[BaseMessage] = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]

    log.info(
        "agent.tool_loop.started",
        agent=agent_name,
        max_iterations=max_iterations,
        tools=[tool.name for tool in tools],
    )
    loop_start = time.perf_counter()

    for iteration in range(1, max_iterations + 1):
        response = llm_with_tools.invoke(messages)
        messages.append(response)

        if not response.tool_calls:
            duration_ms = (time.perf_counter() - loop_start) * 1000
            log.info(
                "agent.tool_loop.completed",
                agent=agent_name,
                iterations=iteration,
                reason="no_tool_calls",
                duration_ms=round(duration_ms, 2),
            )
            return str(response.content or ""), messages

        tool_names = [tool_call["name"] for tool_call in response.tool_calls]
        log.info(
            "agent.tool_loop.iteration",
            agent=agent_name,
            iteration=iteration,
            tool_calls=tool_names,
        )

        for tool_call in response.tool_calls:
            tool = tool_map.get(tool_call["name"])
            if tool is None:
                observation = f"Unknown tool: {tool_call['name']}"
                log.warning(
                    "agent.tool_loop.unknown_tool",
                    agent=agent_name,
                    iteration=iteration,
                    tool=tool_call["name"],
                )
            else:
                try:
                    observation = str(tool.invoke(tool_call["args"]))
                    log.debug(
                        "agent.tool_loop.tool_invoked",
                        agent=agent_name,
                        iteration=iteration,
                        tool=tool_call["name"],
                        observation_chars=len(observation),
                    )
                except Exception as exc:  # noqa: BLE001
                    observation = f"Tool error: {exc}"
                    log.warning(
                        "agent.tool_loop.tool_failed",
                        agent=agent_name,
                        iteration=iteration,
                        tool=tool_call["name"],
                        error=str(exc),
                    )

            messages.append(
                ToolMessage(
                    content=observation,
                    tool_call_id=tool_call["id"],
                )
            )

    duration_ms = (time.perf_counter() - loop_start) * 1000
    log.warning(
        "agent.tool_loop.completed",
        agent=agent_name,
        iterations=max_iterations,
        reason="max_iterations",
        duration_ms=round(duration_ms, 2),
    )
    return str(messages[-1].content or ""), messages
