from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, Field


class GenerateType(StrEnum):
    FEATURE_BREAKDOWN = "featurebreakdown"


class Epic(BaseModel):
    epic_id: str
    title: str
    goal: str
    business_value: str
    scope: str
    success_metrics: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    out_of_scope: list[str] = Field(default_factory=list)


class UserStory(BaseModel):
    story_id: str
    epic_id: str
    title: str
    role: str
    action: str
    benefit: str
    priority: Literal["Must Have", "Should Have", "Could Have", "Won't Have"]
    acceptance_criteria: list[str] = Field(default_factory=list)
    notes: str = ""


class ValidationResult(BaseModel):
    valid: bool
    epic_count: int
    story_count: int
    issues: list[str] = Field(default_factory=list)


class WorkflowProgressEvent(BaseModel):
    step: str
    status: Literal["started", "completed", "failed"]
    message: str
    progress_pct: int = Field(ge=0, le=100)
    meta: dict | None = None


class FeatureBreakdownResponse(BaseModel):
    type: Literal[GenerateType.FEATURE_BREAKDOWN] = GenerateType.FEATURE_BREAKDOWN
    analysis: str
    epics: list[Epic]
    stories: list[UserStory]
    validation: ValidationResult
    output_path: str
    markdown: str


# Add new response models to this union as more `type` values are introduced.
GenerateResponse = Annotated[
    FeatureBreakdownResponse,
    Field(discriminator="type"),
]
