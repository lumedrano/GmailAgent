"""
models.py
Pydantic state models for the entire pipeline.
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
    APPROVE_DRAFT = "approve_draft"     # user says "yes send it" / "looks good"
    UNKNOWN = "unknown"


# ─────────────────────────────────────────────
# Conversation history
# ─────────────────────────────────────────────

class ConversationMessage(BaseModel):
    """A single turn in the conversation history."""
    role: str           # "user" or "assistant"
    content: str
    intent: Optional[str] = None    # what intent was detected for this turn


# ─────────────────────────────────────────────
# Router
# ─────────────────────────────────────────────

class RouterDecision(BaseModel):
    intent: IntentType
    response_mode: str     # "pipeline" | "direct" | "guardrail"
    confidence: float = Field(ge=0.0, le=1.0)
    extracted_params: dict = Field(default_factory=dict)
    reasoning: str = ""
    direct_response: Optional[str] = None

    # Extracted fields
    to: Optional[str] = None
    subject: Optional[str] = None
    body: Optional[str] = None
    event_summary: Optional[str] = None
    event_date: Optional[str] = None
    event_start: Optional[str] = None
    event_end: Optional[str] = None

    # Context references — filled by orchestrator from history
    referenced_email_id: Optional[str] = None      # which email the user is referring to
    referenced_email_from: Optional[str] = None    # sender name/address from context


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
# Draft pending approval
# ─────────────────────────────────────────────

class PendingDraft(BaseModel):
    """
    A draft waiting for user approval before sending.
    Stored in session so the next message can approve/edit it.
    """
    email_id: str
    thread_id: str
    to: str
    subject: str
    draft: str
    urgency: str = "medium"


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
    proposed_timezone: Optional[str] = "America/Chicago"
    notes: Optional[str] = None
    conflict: bool = False
    conflict_details: Optional[str] = None


# ─────────────────────────────────────────────
# Session — persisted across requests
# ─────────────────────────────────────────────

class UserSession(BaseModel):
    """
    Persisted per user in MongoDB.
    Carries conversation history and any pending drafts across requests.
    """
    user_email: str
    history: list[ConversationMessage] = Field(default_factory=list)
    pending_drafts: list[PendingDraft] = Field(default_factory=list)
    last_email_context: list[dict] = Field(default_factory=list)  # last fetched emails (id, from, subject)


# ─────────────────────────────────────────────
# Pipeline state — single request run
# ─────────────────────────────────────────────

class PipelineState(BaseModel):
    user_email: str
    user_name: str = ""
    user_message: str = ""

    # Injected from session before pipeline runs
    history: list[ConversationMessage] = Field(default_factory=list)
    pending_drafts: list[PendingDraft] = Field(default_factory=list)
    last_email_context: list[dict] = Field(default_factory=list)

    # Router
    router_decision: Optional[RouterDecision] = None

    # Email pipeline
    raw_emails: list[dict] = Field(default_factory=list)
    processed_emails: list[ProcessedEmail] = Field(default_factory=list)
    calendar_proposals: list[CalendarProposal] = Field(default_factory=list)

    # New pending drafts generated this run — saved back to session after
    new_pending_drafts: list[PendingDraft] = Field(default_factory=list)

    # Step log — tool chips in UI
    steps: list[StepLog] = Field(default_factory=list)

    # Output
    digest: Optional[dict] = None
    direct_response: Optional[str] = None


class StepLog(BaseModel):
    agent: str
    action: str
    status: str = "done"
    detail: str = ""


PipelineState.model_rebuild()