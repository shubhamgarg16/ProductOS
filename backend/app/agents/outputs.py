"""Structured output for every agent. Claims carry their basis and the evidence they rest on."""
from typing import Literal

from pydantic import BaseModel, Field

Basis = Literal["measured", "inferred", "assumption"]


class Claim(BaseModel):
    text: str
    basis: Basis = Field(description="measured: stated by cited evidence. inferred: follows from it. assumption: not checked.")
    evidence_ids: list[str] = Field(description="Ids from the evidence list. Required for measured and inferred claims.")


class Recommendation(BaseModel):
    title: str
    why: str
    timing: Literal["now", "next", "later"]
    how_to_check: str = Field(description="What result would show this worked")
    basis: Basis
    evidence_ids: list[str]


class AgentOutput(BaseModel):
    summary: str = Field(description="The answer in two or three plain sentences")
    assumptions: list[str]
    data_gaps: list[str] = Field(description="What the data could not answer")


class AnalyticsOutput(AgentOutput):
    findings: list[Claim]
    recommendations: list[Recommendation]


class PainPoint(BaseModel):
    theme: str
    problem: str
    severity: Literal["high", "medium", "low"]
    basis: Basis
    evidence_ids: list[str]


class CustomerOutput(AgentOutput):
    pain_points: list[PainPoint]
    findings: list[Claim]
    opportunities: list[Recommendation]


class Decision(BaseModel):
    item: str
    verdict: Literal["do now", "next", "later", "drop", "investigate"]
    reason: str
    basis: Basis
    evidence_ids: list[str]


class StrategyOutput(AgentOutput):
    decisions: list[Decision]
    unmet_needs: list[Claim] = Field(description="Important customer or product problems with no roadmap item")
    recommendations: list[Recommendation]
    risks: list[str]


class CompetitiveOutput(AgentOutput):
    gaps: list[Claim]
    advantages: list[Claim]
    opportunities: list[Recommendation]


class Goal(BaseModel):
    metric: str
    baseline: str = Field(description="From evidence, or 'Not measured'")
    target: str
    timeframe: str
    basis: Basis
    evidence_ids: list[str]


class Requirement(BaseModel):
    id: str
    priority: Literal["P0", "P1", "P2"]
    requirement: str
    acceptance: str = Field(description="A test an engineer can run")


class EdgeCase(BaseModel):
    situation: str
    behaviour: str


class TrackedEvent(BaseModel):
    name: str
    fires_when: str
    properties: list[str]


class PRDOutput(AgentOutput):
    title: str
    problem: list[Claim]
    users: list[str]
    goals: list[Goal]
    guardrails: list[str]
    non_goals: list[str]
    user_stories: list[str]
    requirements: list[Requirement]
    edge_cases: list[EdgeCase]
    technical_notes: list[str]
    events: list[TrackedEvent]
    rollout: list[str]
    risks: list[str]
    open_questions: list[str]


class KeyPoint(Claim):
    agent: Literal["analytics", "customer", "competitive", "strategy", "prd"]


class CopilotOutput(AgentOutput):
    key_points: list[KeyPoint]
    next_steps: list[Recommendation]


AgentId = Literal["analytics", "customer", "competitive", "strategy", "prd"]


class Route(BaseModel):
    agents: list[AgentId] = Field(description="The fewest agents that can answer. Empty if the question is not product work.")
    reason: str
