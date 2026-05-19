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
            "I cannot do that. This assistant only supports BOQ generation "
            "from contractor estimates vs BRS (Kandy, Sri Lanka)."
        )
    }


def route_after_classify(state: WorkFlowState) -> str:
    return "boq" if state.get("intent") == "boq" else "unsupported"
