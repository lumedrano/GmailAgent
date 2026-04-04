"""
orchestrator.py
Coordinates the multi-agent email pipeline using typed Pydantic state.
Router agent decides which pipeline to run — no keyword matching anywhere.
"""

from auth.auth_service import get_services_for_user
from agents.intake_agent import IntakeAgent
from agents.classifier_agent import ClassifierAgent
from agents.drafter_agent import DrafterAgent
from agents.calendar_agent import CalendarAgent
from agents.digest_agent import DigestAgent
from agents.router_agent import RouterAgent
from models.models import (
    PipelineState, ProcessedEmail, CalendarProposal,
    EmailClassification, RouterDecision, IntentType, StepLog
)


class EmailOrchestrator:
    """
    Coordinates the full email pipeline using typed PipelineState.
    """

    def __init__(self, user_email: str, user_name: str = ""):
        self.user_email = user_email

        gmail_svc, gcal_svc = get_services_for_user(user_email)

        self.intake = IntakeAgent(gmail_service=gmail_svc)
        self.classifier = ClassifierAgent()
        self.drafter = DrafterAgent(user_name=user_name)
        self.calendar = CalendarAgent(gcal_service=gcal_svc)
        self.digest = DigestAgent()
        self.router = RouterAgent()

    def run(self, user_message: str, max_emails: int = 10) -> PipelineState:
        state = PipelineState(
            user_email=self.user_email,
            user_message=user_message
        )

        # ─────────────────────────────────────────────
        # Step 1: Route
        # ─────────────────────────────────────────────
        self._log(state, "RouterAgent", f'Interpreting: "{user_message}"')

        decision = self.router.route(user_message)
        state.router_decision = decision

        self._log(
            state,
            "RouterAgent",
            f"Intent: {decision.intent.value} ({int(decision.confidence * 100)}%) | Mode: {decision.response_mode}"
        )

        # ─────────────────────────────────────────────
        # NEW: Handle response_mode FIRST (critical)
        # ─────────────────────────────────────────────
        if decision.response_mode == "direct":
            self._log(state, "RouterAgent", "Direct response (no pipeline)")
            state.direct_response = decision.direct_response or "I'm here to help!"
            return state

        if decision.response_mode == "guardrail":
            self._log(state, "RouterAgent", "Guardrail triggered", status="error")
            state.direct_response = decision.direct_response or "Sorry, I can't help with that."
            return state

        # ─────────────────────────────────────────────
        # Step 2: Dispatch pipelines
        # ─────────────────────────────────────────────
        intent = decision.intent

        if intent == IntentType.CHECK_EMAIL:
            self._run_email_pipeline(state, max_emails)

        elif intent == IntentType.SEND_EMAIL:
            self._run_send_email(state, decision)

        elif intent == IntentType.CREATE_EVENT:
            self._run_create_event(state, decision)

        elif intent == IntentType.LIST_EVENTS:
            self._run_list_events(state)

        elif intent == IntentType.DELETE_EVENT:
            state.direct_response = (
                "To delete an event, please say: 'delete event [event ID]'. "
                "You can get the event ID by listing your events first."
            )

        elif intent == IntentType.REPLY_EMAIL:
            self._run_email_pipeline(state, max_emails)
            state.direct_response = (
                "I've loaded your emails and prepared drafts for those needing replies. "
                "Check the digest above."
            )

        else:
            # Clean fallback
            self._log(state, "RouterAgent", "Unknown intent fallback")
            state.direct_response = (
                decision.direct_response
                or "I'm not sure how to help with that yet."
            )

        return state

    # ─────────────────────────────────────────────
    # Pipelines
    # ─────────────────────────────────────────────

    def _run_email_pipeline(self, state: PipelineState, max_emails: int):
        self._log(state, "IntakeAgent", "Fetching unread emails")
        raw_emails = self.intake.fetch(max_results=max_emails)
        state.raw_emails = raw_emails

        if not raw_emails:
            state.digest = {
                "briefing": "No unread emails.",
                "needs_action_today": [],
                "fyi_this_week": [],
                "ignored": [],
                "calendar_proposals": []
            }
            self._log(state, "IntakeAgent", "No unread emails found")
            return

        self._log(state, "IntakeAgent", f"Found {len(raw_emails)} unread emails")
        self._log(state, "ClassifierAgent", f"Classifying {len(raw_emails)} emails")

        classifications = self.classifier.classify_batch(raw_emails)

        for raw, label_dict in zip(raw_emails, classifications):
            label = EmailClassification(**label_dict)

            processed = ProcessedEmail(
                id=raw["id"],
                thread_id=raw["thread_id"],
                **{"from": raw["from"]},
                subject=raw.get("subject", ""),
                snippet=raw.get("snippet", ""),
                body=raw.get("body", ""),
                index=raw.get("index", 0),
                classification=label
            )

            if label.requires_reply:
                self._log(state, "DrafterAgent", f'Drafting reply to "{raw.get("subject", "")}"')
                draft_result = self.drafter.draft(raw, label_dict)
                processed.draft = draft_result.get("draft")

            if label.has_scheduling_intent:
                self._log(state, "CalendarAgent", f'Extracting schedule from "{raw.get("subject", "")}"')
                proposal_dict = self.calendar.handle(raw, label_dict)

                proposal = CalendarProposal(**{
                    k: v for k, v in proposal_dict.items()
                    if k in CalendarProposal.model_fields
                })

                state.calendar_proposals.append(proposal)

            state.processed_emails.append(processed)

        self._log(state, "DigestAgent", "Generating daily briefing")

        context = {
            "raw_emails": raw_emails,
            "classifications": classifications,
            "drafts": [
                {"email_id": e.id, "draft": e.draft}
                for e in state.processed_emails if e.draft
            ],
            "calendar_proposals": [p.model_dump() for p in state.calendar_proposals]
        }

        state.digest = self.digest.summarize(context)
        self._log(state, "DigestAgent", "Briefing ready")

    def _run_send_email(self, state: PipelineState, decision: RouterDecision):
        to = decision.to
        subject = decision.subject or "(no subject)"
        body = decision.body or ""

        if not to:
            state.direct_response = "Who should I send the email to? Please include an email address."
            return

        self._log(state, "IntakeAgent", f"Sending email to {to}")
        result = self.intake.send(to=to, subject=subject, body=body)

        if result.get("success"):
            state.direct_response = f"✅ Email sent to {to}."
            self._log(state, "IntakeAgent", "Email sent successfully")
        else:
            state.direct_response = f"❌ Failed to send: {result.get('message')}"
            self._log(state, "IntakeAgent", "Send failed", status="error")

    def _run_create_event(self, state: PipelineState, decision: RouterDecision):
        if not decision.event_date or not decision.event_start or not decision.event_end:
            proposal = CalendarProposal(
                proposed_summary=decision.event_summary or "Meeting",
                proposed_date=decision.event_date,
                proposed_start=decision.event_start,
                proposed_end=decision.event_end,
            )

            state.calendar_proposals.append(proposal)

            state.direct_response = (
                f"I'd like to create: **{proposal.proposed_summary}**"
                + (f" on {proposal.proposed_date}" if proposal.proposed_date else "")
                + (f" from {proposal.proposed_start} to {proposal.proposed_end}" if proposal.proposed_start else "")
                + "\n\nPlease confirm or provide any missing date/time details."
            )

            self._log(state, "CalendarAgent", "Partial info — needs confirmation")
            return

        self._log(state, "CalendarAgent", f'Creating: "{decision.event_summary}"')

        proposal = CalendarProposal(
            proposed_summary=decision.event_summary or "Meeting",
            proposed_date=decision.event_date,
            proposed_start=decision.event_start,
            proposed_end=decision.event_end,
        )

        result = self.calendar.create_approved_event(proposal.model_dump())

        if result.get("success"):
            state.direct_response = f"✅ **{proposal.proposed_summary}** created on {proposal.proposed_date}."
            self._log(state, "CalendarAgent", "Event created")
        else:
            state.direct_response = f"❌ Could not create event: {result.get('error')}"
            self._log(state, "CalendarAgent", "Event creation failed", status="error")

    def _run_list_events(self, state: PipelineState):
        self._log(state, "CalendarAgent", "Fetching upcoming events")
        events = self.calendar.tools.list_events(max_results=10)

        if not events or (len(events) == 1 and "error" in events[0]):
            state.direct_response = "No upcoming events found."
            return

        lines = ["**📅 Upcoming Events:**\n"]

        for e in events:
            lines.append(f"- **{e.get('summary', 'No title')}** — {e.get('start', '')}")

        state.direct_response = "\n".join(lines)
        self._log(state, "CalendarAgent", f"Found {len(events)} events")

    # ─────────────────────────────────────────────
    # Helpers
    # ─────────────────────────────────────────────

    def _log(self, state: PipelineState, agent: str, action: str, status: str = "done", detail: str = ""):
        state.steps.append(StepLog(agent=agent, action=action, status=status, detail=detail))