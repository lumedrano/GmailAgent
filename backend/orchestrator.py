# """
# orchestrator.py
# Coordinates the multi-agent email pipeline using typed Pydantic state.
# Router agent decides which pipeline to run — no keyword matching anywhere.
# """

# from auth.auth_service import get_services_for_user
# from agents.intake_agent import IntakeAgent
# from agents.classifier_agent import ClassifierAgent
# from agents.drafter_agent import DrafterAgent
# from agents.calendar_agent import CalendarAgent
# from agents.digest_agent import DigestAgent
# from agents.router_agent import RouterAgent
# from models.models import (
#     PipelineState, ProcessedEmail, CalendarProposal,
#     EmailClassification, RouterDecision, IntentType, StepLog
# )


# class EmailOrchestrator:
#     """
#     Coordinates the full email pipeline using typed PipelineState.

#     Flow:
#         1. Router interprets user message → RouterDecision
#         2. Orchestrator picks the right pipeline based on intent
#         3. Each agent logs its steps to state.steps (shown as tool chips in UI)
#         4. Final state returned to Flask route
#     """

#     def __init__(self, user_email: str, user_name: str = ""):
#         self.user_email = user_email

#         gmail_svc, gcal_svc = get_services_for_user(user_email)

#         self.intake = IntakeAgent(gmail_service=gmail_svc)
#         self.classifier = ClassifierAgent()
#         self.drafter = DrafterAgent(user_name=user_name)
#         self.calendar = CalendarAgent(gcal_service=gcal_svc)
#         self.digest = DigestAgent()
#         self.router = RouterAgent()

#     def run(self, user_message: str, max_emails: int = 10) -> PipelineState:
#         """
#         Main entry point. Routes and runs the appropriate pipeline.

#         Returns:
#             PipelineState with all results + step logs
#         """
#         state = PipelineState(
#             user_email=self.user_email,
#             user_message=user_message
#         )

#         # Step 1: Route
#         self._log(state, "RouterAgent", f'Interpreting: "{user_message}"')
#         decision = self.router.route(user_message)
#         state.router_decision = decision
#         self._log(state, "RouterAgent", f"Intent: {decision.intent.value} ({int(decision.confidence * 100)}% confident)")

#         # Step 2: Dispatch based on intent
#         intent = decision.intent

#         if intent == IntentType.CHECK_EMAIL:
#             self._run_email_pipeline(state, max_emails)

#         elif intent == IntentType.SEND_EMAIL:
#             self._run_send_email(state, decision)

#         elif intent == IntentType.CREATE_EVENT:
#             self._run_create_event(state, decision)

#         elif intent == IntentType.LIST_EVENTS:
#             self._run_list_events(state)

#         elif intent == IntentType.DELETE_EVENT:
#             state.direct_response = "To delete an event, please say: 'delete event [event ID]'. You can get the event ID by listing your events first."

#         elif intent == IntentType.REPLY_EMAIL:
#             self._run_email_pipeline(state, max_emails)
#             state.direct_response = "I've loaded your emails and prepared drafts for those needing replies. Check the digest above."

#         else:
#             state.direct_response = (
#                 "I can help you check emails, send emails, reply to emails, "
#                 "create calendar events, or list your schedule. What would you like to do?"
#             )

#         return state

#     # ─────────────────────────────────────────────
#     # Pipelines
#     # ─────────────────────────────────────────────

#     def _run_email_pipeline(self, state: PipelineState, max_emails: int):
#         """Full email fetch → classify → draft → digest pipeline."""

#         self._log(state, "IntakeAgent", "Fetching unread emails")
#         raw_emails = self.intake.fetch(max_results=max_emails)
#         state.raw_emails = raw_emails

#         if not raw_emails:
#             state.digest = {
#                 "briefing": "No unread emails.",
#                 "needs_action_today": [],
#                 "fyi_this_week": [],
#                 "ignored": [],
#                 "calendar_proposals": []
#             }
#             self._log(state, "IntakeAgent", "No unread emails found")
#             return

#         self._log(state, "IntakeAgent", f"Found {len(raw_emails)} unread emails")
#         self._log(state, "ClassifierAgent", f"Classifying {len(raw_emails)} emails")
#         classifications = self.classifier.classify_batch(raw_emails)

#         for raw, label_dict in zip(raw_emails, classifications):
#             label = EmailClassification(**label_dict)
#             processed = ProcessedEmail(
#                 id=raw["id"],
#                 thread_id=raw["thread_id"],
#                 **{"from": raw["from"]},
#                 subject=raw.get("subject", ""),
#                 snippet=raw.get("snippet", ""),
#                 body=raw.get("body", ""),
#                 index=raw.get("index", 0),
#                 classification=label
#             )

#             if label.requires_reply:
#                 self._log(state, "DrafterAgent", f'Drafting reply to "{raw.get("subject", "")}"')
#                 draft_result = self.drafter.draft(raw, label_dict)
#                 processed.draft = draft_result.get("draft")

#             if label.has_scheduling_intent:
#                 self._log(state, "CalendarAgent", f'Extracting schedule from "{raw.get("subject", "")}"')
#                 proposal_dict = self.calendar.handle(raw, label_dict)
#                 try:
#                     proposal = CalendarProposal(
#                         source_email_id=proposal_dict.get("source_email_id"),
#                         from_address=proposal_dict.get("from") or proposal_dict.get("from_address"),
#                         proposed_summary=proposal_dict.get("proposed_summary", "Meeting"),
#                         proposed_date=proposal_dict.get("proposed_date"),
#                         proposed_start=proposal_dict.get("proposed_start"),
#                         proposed_end=proposal_dict.get("proposed_end"),
#                         proposed_timezone=proposal_dict.get("proposed_timezone", "America/Chicago"),
#                         notes=proposal_dict.get("notes"),
#                         conflict=bool(proposal_dict.get("conflict", False)),
#                         conflict_details=proposal_dict.get("conflict_details"),
#                     )
#                     state.calendar_proposals.append(proposal)
#                 except Exception as e:
#                     self._log(state, "CalendarAgent", f"Proposal parse failed: {e}", status="error")

#             state.processed_emails.append(processed)

#         self._log(state, "DigestAgent", "Generating daily briefing")
#         context = {
#             "raw_emails": raw_emails,
#             "classifications": classifications,
#             "drafts": [
#                 {"email_id": e.id, "draft": e.draft}
#                 for e in state.processed_emails if e.draft
#             ],
#             "calendar_proposals": [p.model_dump() for p in state.calendar_proposals]
#         }
#         state.digest = self.digest.summarize(context)
#         self._log(state, "DigestAgent", "Briefing ready")

#     def _run_send_email(self, state: PipelineState, decision: RouterDecision):
#         to = decision.to
#         subject = decision.subject or "(no subject)"
#         body = decision.body or ""

#         if not to:
#             state.direct_response = "Who should I send the email to? Please include an email address."
#             return

#         self._log(state, "IntakeAgent", f"Sending email to {to}")
#         result = self.intake.send(to=to, subject=subject, body=body)

#         if result.get("success"):
#             state.direct_response = f"✅ Email sent to {to}."
#             self._log(state, "IntakeAgent", "Email sent successfully")
#         else:
#             state.direct_response = f"❌ Failed to send: {result.get('message')}"
#             self._log(state, "IntakeAgent", "Send failed", status="error")

#     def _run_create_event(self, state: PipelineState, decision: RouterDecision):
#         if not decision.event_date or not decision.event_start or not decision.event_end:
#             proposal = CalendarProposal(
#                 proposed_summary=decision.event_summary or "Meeting",
#                 proposed_date=decision.event_date,
#                 proposed_start=decision.event_start,
#                 proposed_end=decision.event_end,
#             )
#             state.calendar_proposals.append(proposal)
#             state.direct_response = (
#                 f"I'd like to create: **{proposal.proposed_summary}**"
#                 + (f" on {proposal.proposed_date}" if proposal.proposed_date else "")
#                 + (f" from {proposal.proposed_start} to {proposal.proposed_end}" if proposal.proposed_start else "")
#                 + "\n\nPlease confirm or provide any missing date/time details."
#             )
#             self._log(state, "CalendarAgent", "Partial info — needs confirmation")
#             return

#         self._log(state, "CalendarAgent", f'Creating: "{decision.event_summary}"')
#         proposal = CalendarProposal(
#             proposed_summary=decision.event_summary or "Meeting",
#             proposed_date=decision.event_date,
#             proposed_start=decision.event_start,
#             proposed_end=decision.event_end,
#         )
#         result = self.calendar.create_approved_event(proposal.model_dump())

#         if result.get("success"):
#             state.direct_response = f"✅ **{proposal.proposed_summary}** created on {proposal.proposed_date}."
#             self._log(state, "CalendarAgent", "Event created")
#         else:
#             state.direct_response = f"❌ Could not create event: {result.get('error')}"
#             self._log(state, "CalendarAgent", "Event creation failed", status="error")

#     def _run_list_events(self, state: PipelineState):
#         self._log(state, "CalendarAgent", "Fetching upcoming events")
#         events = self.calendar.tools.list_events(max_results=10)

#         if not events or (len(events) == 1 and "error" in events[0]):
#             state.direct_response = "No upcoming events found."
#             return

#         lines = ["**📅 Upcoming Events:**\n"]
#         for e in events:
#             lines.append(f"- **{e.get('summary', 'No title')}** — {e.get('start', '')}")

#         state.direct_response = "\n".join(lines)
#         self._log(state, "CalendarAgent", f"Found {len(events)} events")

#     # ─────────────────────────────────────────────
#     # Approval actions
#     # ─────────────────────────────────────────────

#     def approve_and_send_draft(self, state: PipelineState, email_id: str, edited_draft: str = None) -> dict:
#         processed = next((e for e in state.processed_emails if e.id == email_id), None)
#         if not processed:
#             return {"success": False, "message": f"No email found with id {email_id}"}

#         reply_text = edited_draft or processed.draft
#         if not reply_text:
#             return {"success": False, "message": "No draft available for this email"}

#         raw_email = next((e for e in state.raw_emails if e["id"] == email_id), None)
#         if not raw_email:
#             return {"success": False, "message": "Original email not found"}

#         return self.intake.reply(raw_email, reply_text)

#     def approve_calendar_event(self, state: PipelineState, source_email_id: str, overrides: dict = None) -> dict:
#         proposal = next(
#             (p for p in state.calendar_proposals if p.source_email_id == source_email_id),
#             None
#         )
#         if not proposal:
#             return {"success": False, "error": "No proposal found for that email"}

#         proposal_dict = proposal.model_dump()
#         if overrides:
#             proposal_dict.update(overrides)

#         return self.calendar.create_approved_event(proposal_dict)

#     # ─────────────────────────────────────────────
#     # Helpers
#     # ─────────────────────────────────────────────

#     def _log(self, state: PipelineState, agent: str, action: str, status: str = "done", detail: str = ""):
#         state.steps.append(StepLog(agent=agent, action=action, status=status, detail=detail))



"""
orchestrator.py
Coordinates the multi-agent pipeline with session memory and draft approval.
"""

from auth.auth_service import get_services_for_user, get_session, save_session
from agents.intake_agent import IntakeAgent
from agents.classifier_agent import ClassifierAgent
from agents.drafter_agent import DrafterAgent
from agents.calendar_agent import CalendarAgent
from agents.digest_agent import DigestAgent
from agents.router_agent import RouterAgent
from models.models import (
    PipelineState, ProcessedEmail, CalendarProposal,
    EmailClassification, RouterDecision, IntentType, StepLog,
    ConversationMessage, PendingDraft, UserSession
)


class EmailOrchestrator:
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
        # ── Load session ──────────────────────────────────────────────
        session = get_session(self.user_email)

        state = PipelineState(
            user_email=self.user_email,
            user_message=user_message,
            history=[ConversationMessage(**m) for m in session.get("history", [])],
            pending_drafts=[PendingDraft(**d) for d in session.get("pending_drafts", [])],
            last_email_context=session.get("last_email_context", [])
        )

        # ── Route ─────────────────────────────────────────────────────
        self._log(state, "RouterAgent", f'Interpreting: "{user_message}"')
        decision = self.router.route(user_message, history=state.history)
        state.router_decision = decision

        self._log(state, "RouterAgent", f"Intent: {decision.intent.value} ({int(decision.confidence * 100)}% confident)")

        # ── Handle response modes ─────────────────────────────────────
        if decision.response_mode == "direct":
            state.direct_response = decision.direct_response or "I'm here to help!"
            self._save_to_session(state, user_message, state.direct_response)
            return state

        if decision.response_mode == "guardrail":
            state.direct_response = decision.direct_response or "Sorry, I can't help with that."
            self._save_to_session(state, user_message, state.direct_response)
            return state

        # ── Dispatch intent ───────────────────────────────────────────
        intent = decision.intent

        if intent == IntentType.APPROVE_DRAFT:
            self._run_approve_draft(state, decision)

        elif intent == IntentType.CHECK_EMAIL:
            self._run_email_pipeline(state, max_emails)

        elif intent == IntentType.REPLY_EMAIL:
            # Try to resolve which email from context before fetching
            self._run_reply_with_context(state, decision, max_emails)

        elif intent == IntentType.SEND_EMAIL:
            self._run_send_email(state, decision)

        elif intent == IntentType.CREATE_EVENT:
            self._run_create_event(state, decision)

        elif intent == IntentType.LIST_EVENTS:
            self._run_list_events(state)

        elif intent == IntentType.DELETE_EVENT:
            state.direct_response = "To delete an event, say: 'delete event [event ID]'. List your events first to get the ID."

        else:
            state.direct_response = decision.direct_response or "I can help you check emails, send emails, reply to emails, create calendar events, or list your schedule."

        # ── Save session ──────────────────────────────────────────────
        response_text = self._get_response_text(state)
        self._save_to_session(state, user_message, response_text)

        return state

    # ─────────────────────────────────────────────
    # Pipelines
    # ─────────────────────────────────────────────

    def _run_email_pipeline(self, state: PipelineState, max_emails: int):
        self._log(state, "IntakeAgent", "Fetching unread emails")
        raw_emails = self.intake.fetch(max_results=max_emails)
        state.raw_emails = raw_emails

        if not raw_emails:
            state.digest = {"briefing": "No unread emails.", "needs_action_today": [], "fyi_this_week": [], "ignored": [], "calendar_proposals": []}
            self._log(state, "IntakeAgent", "No unread emails found")
            return

        self._log(state, "IntakeAgent", f"Found {len(raw_emails)} unread emails")

        # Save email context for future reference resolution
        state.last_email_context = [
            {"id": e["id"], "from": e.get("from", ""), "subject": e.get("subject", "")}
            for e in raw_emails
        ]

        self._log(state, "ClassifierAgent", f"Classifying {len(raw_emails)} emails")
        classifications = self.classifier.classify_batch(raw_emails)

        for raw, label_dict in zip(raw_emails, classifications):
            label = EmailClassification(**label_dict)
            processed = ProcessedEmail(
                id=raw["id"], thread_id=raw["thread_id"],
                **{"from": raw["from"]},
                subject=raw.get("subject", ""), snippet=raw.get("snippet", ""),
                body=raw.get("body", ""), index=raw.get("index", 0),
                classification=label
            )

            if label.requires_reply:
                self._log(state, "DrafterAgent", f'Drafting reply to "{raw.get("subject", "")}"')
                draft_result = self.drafter.draft(raw, label_dict)
                processed.draft = draft_result.get("draft")

                # Queue draft for approval instead of auto-sending
                pending = PendingDraft(
                    email_id=raw["id"],
                    thread_id=raw["thread_id"],
                    to=raw.get("from", ""),
                    subject=f"Re: {raw.get('subject', '')}",
                    draft=draft_result.get("draft", ""),
                    urgency=label_dict.get("urgency", "medium")
                )
                state.new_pending_drafts.append(pending)

            if label.has_scheduling_intent:
                self._log(state, "CalendarAgent", f'Extracting schedule from "{raw.get("subject", "")}"')
                proposal_dict = self.calendar.handle(raw, label_dict)
                try:
                    proposal = CalendarProposal(
                        source_email_id=proposal_dict.get("source_email_id"),
                        from_address=proposal_dict.get("from") or proposal_dict.get("from_address"),
                        proposed_summary=proposal_dict.get("proposed_summary", "Meeting"),
                        proposed_date=proposal_dict.get("proposed_date"),
                        proposed_start=proposal_dict.get("proposed_start"),
                        proposed_end=proposal_dict.get("proposed_end"),
                        proposed_timezone=proposal_dict.get("proposed_timezone") or "America/Chicago",
                        notes=proposal_dict.get("notes"),
                        conflict=bool(proposal_dict.get("conflict", False)),
                        conflict_details=proposal_dict.get("conflict_details"),
                    )
                    state.calendar_proposals.append(proposal)
                except Exception as e:
                    self._log(state, "CalendarAgent", f"Proposal parse failed: {e}", status="error")

            state.processed_emails.append(processed)

        self._log(state, "DigestAgent", "Generating daily briefing")
        context = {
            "raw_emails": raw_emails,
            "classifications": classifications,
            "drafts": [{"email_id": e.id, "draft": e.draft} for e in state.processed_emails if e.draft],
            "calendar_proposals": [p.model_dump() for p in state.calendar_proposals]
        }
        state.digest = self.digest.summarize(context)

        # Append pending draft notice to briefing if any drafts queued
        if state.new_pending_drafts:
            count = len(state.new_pending_drafts)
            notice = f"\n\n📝 **{count} draft repl{'y' if count == 1 else 'ies'} ready for your review.** Say **\"show drafts\"** to review, or **\"send all drafts\"** to send them all."
            if state.digest and state.digest.get("briefing"):
                state.digest["briefing"] += notice

        self._log(state, "DigestAgent", "Briefing ready")

    def _run_reply_with_context(self, state: PipelineState, decision: RouterDecision, max_emails: int):
        """
        Reply pipeline. Tries to resolve which email from session context
        before fetching fresh emails.
        """
        referenced = decision.referenced_email_from
        email_context = state.last_email_context

        # Try to find the email in session context first
        matched = None
        if referenced and email_context:
            ref_lower = referenced.lower()
            matched = next(
                (e for e in email_context
                 if ref_lower in e.get("from", "").lower() or ref_lower in e.get("subject", "").lower()),
                None
            )

        if matched:
            self._log(state, "IntakeAgent", f"Resolved email from context: {matched.get('subject', '')}")
        else:
            self._log(state, "IntakeAgent", "Fetching emails to find the right one")

        # Run full pipeline — this also fetches and drafts
        self._run_email_pipeline(state, max_emails)

        # If user specified who to reply to, surface just that draft
        if referenced and state.new_pending_drafts:
            ref_lower = referenced.lower()
            matching_drafts = [
                d for d in state.new_pending_drafts
                if ref_lower in d.to.lower() or ref_lower in d.subject.lower()
            ]
            if matching_drafts:
                draft = matching_drafts[0]
                state.direct_response = (
                    f"Here's the draft reply to **{draft.to}**:\n\n"
                    f"**Subject:** {draft.subject}\n\n"
                    f"{draft.draft}\n\n"
                    f"Say **\"send it\"** to send, or tell me what to change."
                )
                return

        # Fallback — show all pending drafts
        if state.new_pending_drafts:
            self._format_pending_drafts_response(state)

    def _run_approve_draft(self, state: PipelineState, decision: RouterDecision):
        """User said 'yes send it' / 'looks good' / 'send that'."""
        pending = state.pending_drafts

        if not pending:
            state.direct_response = "No drafts are waiting for approval. Check your emails first to generate drafts."
            return

        if len(pending) == 1:
            # Auto-send the single pending draft
            draft = pending[0]
            self._log(state, "IntakeAgent", f"Sending approved draft to {draft.to}")
            raw_email = {"id": draft.email_id, "thread_id": draft.thread_id, "from": draft.to, "subject": draft.subject}
            result = self.intake.reply(raw_email, draft.draft)

            if result.get("success"):
                state.direct_response = f"✅ Reply sent to **{draft.to}**."
                state.new_pending_drafts = []  # clear after sending
                self._log(state, "IntakeAgent", "Draft sent successfully")
            else:
                state.direct_response = f"❌ Failed to send: {result.get('message')}"
                self._log(state, "IntakeAgent", "Send failed", status="error")
        else:
            # Multiple drafts — ask which one
            lines = ["You have multiple drafts waiting. Which would you like to send?\n"]
            for i, d in enumerate(pending, 1):
                lines.append(f"{i}. Reply to **{d.to}** — _{d.subject}_")
            lines.append("\nSay the number or name to send that one, or **\"send all\"** to send everything.")
            state.direct_response = "\n".join(lines)

    def _format_pending_drafts_response(self, state: PipelineState):
        """Show all pending drafts for review."""
        drafts = state.new_pending_drafts
        if not drafts:
            return
        lines = [f"📝 **{len(drafts)} draft{'s' if len(drafts) > 1 else ''} ready for review:**\n"]
        for i, d in enumerate(drafts, 1):
            lines.append(f"**{i}. To: {d.to}**")
            lines.append(f"_{d.subject}_\n")
            lines.append(d.draft)
            lines.append("\n---\n")
        lines.append("Say **\"send it\"** to send, **\"send all drafts\"** for all, or tell me what to change.")
        state.direct_response = "\n".join(lines)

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
    # Session helpers
    # ─────────────────────────────────────────────

    def _get_response_text(self, state: PipelineState) -> str:
        if state.direct_response:
            return state.direct_response
        if state.digest:
            briefing = state.digest.get("briefing", "")
            return briefing if briefing else str(state.digest)
        return "Done."

    def _save_to_session(self, state: PipelineState, user_message: str, assistant_response: str):
        """Append this turn to history and persist all session data."""
        history = [m.model_dump() for m in state.history]

        # Append current turn
        history.append({"role": "user", "content": user_message, "intent": state.router_decision.intent.value if state.router_decision else None})
        history.append({"role": "assistant", "content": assistant_response[:500]})  # truncate long responses

        # Merge pending drafts — new ones from this run + carry over unsent ones
        existing_pending = {d.email_id: d for d in state.pending_drafts}
        for d in state.new_pending_drafts:
            existing_pending[d.email_id] = d

        # If drafts were approved this run, clear them
        if state.router_decision and state.router_decision.intent == IntentType.APPROVE_DRAFT:
            if not state.new_pending_drafts:  # sent successfully
                existing_pending = {}

        save_session(self.user_email, {
            "user_email": self.user_email,
            "history": history,
            "pending_drafts": [d.model_dump() for d in existing_pending.values()],
            "last_email_context": state.last_email_context or state.pending_drafts and []
        })

    def _log(self, state: PipelineState, agent: str, action: str, status: str = "done", detail: str = ""):
        state.steps.append(StepLog(agent=agent, action=action, status=status, detail=detail))