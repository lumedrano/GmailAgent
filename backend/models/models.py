"""
models.py
Pydantic state models for the entire pipeline.
Every agent reads from and writes to these — no more raw dicts flying around.
"""

from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field
from enum import Enum


# ─────────────────────────────────────────────
# Enums
# ─────────────────────────────────────────────

class Urgency(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class EmailCategory(str, Enum):
    WORK = "work"
    PERSONAL = "personal"
    BILLING = "billing"
    NEWSLETTER = "newsletter"
    AUTOMATED = "automated"
    OTHER = "other"


class IntentType(str, Enum):
    CHECK_EMAIL = "check_email"
    SEND_EMAIL = "send_email"
    REPLY_EMAIL = "reply_email"
    CREATE_EVENT = "create_event"
    LIST_EVENTS = "list_events"
    DELETE_EVENT = "delete_event"
    UNKNOWN = "unknown"


# ─────────────────────────────────────────────
# Router — interprets raw user message
# ─────────────────────────────────────────────

class RouterDecision(BaseModel):
    """
    Output of the router agent.
    Tells the orchestrator which pipeline to run based on user intent.
    """
    intent: IntentType
    response_mode: str
    confidence: float = Field(ge=0.0, le=1.0)
    extracted_params: dict = Field(default_factory=dict)
    reasoning: str = ""

    # Extracted fields for direct actions
    to: Optional[str] = None           # for send_email
    subject: Optional[str] = None      # for send_email
    body: Optional[str] = None         # for send_email
    event_summary: Optional[str] = None   # for create_event
    event_date: Optional[str] = None      # for create_event
    event_start: Optional[str] = None     # for create_event
    event_end: Optional[str] = None       # for create_event
    direct_response: Optional[str]=None


# ─────────────────────────────────────────────
# Email classification
# ─────────────────────────────────────────────

class EmailClassification(BaseModel):
    urgency: Urgency = Urgency.MEDIUM
    category: EmailCategory = EmailCategory.OTHER
    requires_reply: bool = False
    has_scheduling_intent: bool = False
    summary: str = ""
    reason: str = ""


class ProcessedEmail(BaseModel):
    """A raw email enriched with classification and optional draft."""
    id: str
    thread_id: str
    from_address: str = Field(alias="from")
    subject: str = ""
    snippet: str = ""
    body: str = ""
    index: int = 0

    classification: Optional[EmailClassification] = None
    draft: Optional[str] = None

    model_config = {"populate_by_name": True}


# ─────────────────────────────────────────────
# Calendar
# ─────────────────────────────────────────────

class CalendarProposal(BaseModel):
    source_email_id: Optional[str] = None
    from_address: Optional[str] = None
    proposed_summary: str = "Meeting"
    proposed_date: Optional[str] = None
    proposed_start: Optional[str] = None
    proposed_end: Optional[str] = None
    proposed_timezone: str = "America/Chicago"
    notes: Optional[str] = None
    conflict: bool = False
    conflict_details: Optional[str] = None


# ─────────────────────────────────────────────
# Pipeline state — single object passed through entire run
# ─────────────────────────────────────────────

class PipelineState(BaseModel):
    """
    The full state of one pipeline run.
    Created by the orchestrator, passed to every agent, returned to the route.
    Replaces the raw context dict entirely.
    """
    user_email: str
    user_name: str = ""
    user_message: str = ""                          # original user message

    # Router
    router_decision: Optional[RouterDecision] = None

    # Email pipeline
    raw_emails: list[dict] = Field(default_factory=list)
    processed_emails: list[ProcessedEmail] = Field(default_factory=list)
    calendar_proposals: list[CalendarProposal] = Field(default_factory=list)

    # Agent step log — shown as tool status in frontend
    steps: list[StepLog] = Field(default_factory=list)

    # Final output
    digest: Optional[dict] = None
    direct_response: Optional[str] = None          # for non-email intents


class StepLog(BaseModel):
    """Tracks what each agent did — shown as tool status chips in the frontend."""
    agent: str
    action: str
    status: str = "done"   # "running" | "done" | "error"
    detail: str = ""


# Fix forward reference
PipelineState.model_rebuild()