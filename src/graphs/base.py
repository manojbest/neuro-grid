"""Base contract for all LangGraph workflows (Java-style interface)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Generic, TypeVar

from config import Settings

# Compiled LangGraph runnable returned by ``build``.
CompiledGraph = Any

StateT = TypeVar("StateT")


class GraphWorkflow(ABC, Generic[StateT]):
    """Interface: every graph exposes ``init``, ``build``, ``run``, and ``arun``."""

    @abstractmethod
    def build(self, state: StateT) -> CompiledGraph:
        """Return the compiled graph."""

    @abstractmethod
    def run(self, state: StateT) -> StateT:
        """Execute the compiled graph and return the final state."""

    @abstractmethod
    async def arun(self, state: StateT) -> StateT:
        """Execute the compiled graph asynchronously and return the final state."""
