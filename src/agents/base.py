"""Base contract for all agents (mirrors :mod:`graphs.base`)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from config import Settings

InputT = TypeVar("InputT")
OutputT = TypeVar("OutputT")


class Agent(ABC, Generic[InputT, OutputT]):
    """Interface: every agent exposes ``init``, ``run``, and ``arun``."""

    @abstractmethod
    def init(self, settings: Settings) -> None:
        """Load configuration for this agent."""

    @abstractmethod
    def run(self, input: InputT) -> OutputT:
        """Execute the agent synchronously."""

    @abstractmethod
    async def arun(self, input: InputT) -> OutputT:
        """Execute the agent asynchronously."""
