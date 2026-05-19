from __future__ import annotations

from typing import Any

from agents.classifier_agent import ClassifierAgent
from graphs.main.state import WorkFlowState


def make_classify_node(agent: ClassifierAgent):
    """Build a classify node bound to the given agent."""

    def classify_node(state: WorkFlowState) -> dict[str, Any]:
        return agent.run(state.get("user_input", ""))

    return classify_node


def boq_node(state: WorkFlowState) -> dict[str, str]:
    return {"response": "BOQ task recognized. (Pipeline not implemented yet.)"}


def unsupported_node(state: WorkFlowState) -> dict[str, str]:
    return {
        "response": (
            "I can only help when you want to generate or compare a Bill of Quantities "
            "(contractor estimate vs BRS, Kandy, Sri Lanka). "
            "Ask me to build or compare a BOQ — general questions are outside my scope."
        )
    }


def route_after_classify(state: WorkFlowState) -> str:
    return "boq" if state.get("intent") == "boq" else "unsupported"
