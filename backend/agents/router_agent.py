"""
agents/router_agent.py
Interprets the user's raw message and decides which pipeline to run.
Replaces brittle keyword matching in the frontend and /chat route.
"""

import json
from models.models import RouterDecision, IntentType
from agents.llm_client import chat

ROUTER_SYSTEM = """You are a routing agent for a personal email and calendar assistant.

Given a user's message, determine their intent and extract any relevant parameters.

Return a JSON object with exactly these fields:
{
  "intent": one of: "check_email" | "send_email" | "reply_email" | "create_event" | "list_events" | "delete_event" | "unknown",
  "response_mode": one of: "pipeline" | "direct" | "guardrail",
  "confidence": float between 0 and 1,
  "reasoning": "one sentence explaining your decision",
  "to": "email address if sending/replying, else null",
  "subject": "email subject if sending, else null",
  "body": "email body if sending, else null",
  "event_summary": "event title if creating an event, else null",
  "event_date": "YYYY-MM-DD if mentioned, else null",
  "event_start": "HH:MM in 24h if mentioned, else null",
  "event_end": "HH:MM in 24h if mentioned, else null",
  "direct_response": "A helpful response if no pipeline is needed, else null",
}

Examples:
- "check my emails" → check_email
- "what's in my inbox" → check_email
- "send an email to bob@example.com about the meeting" → send_email
- "reply to the email from Sarah" → reply_email
- "create a meeting with John tomorrow at 2pm" → create_event
- "schedule a call for Friday 3-4pm" → create_event
- "show my calendar" → list_events
- "what do I have this week" → list_events
- "delete the 3pm event" → delete_event

Rules:
- Use "pipeline" when the request maps to an email/calendar action.
- Use "direct" for:
  - greetings ("hi", "hello")
  - small talk
  - general questions ("what can you do?")
- Use "guardrail" for:
  - unsafe requests
  - unrelated domains (e.g. "write me malware", "hack gmail")
  - anything outside assistant scope

- If response_mode is "direct", you MUST provide a helpful natural language reply in "direct_response".
- If response_mode is "guardrail", provide a polite refusal in "direct_response".

Return ONLY the JSON object, no markdown.
"""


class RouterAgent:
    """
    Router Agent — the first agent in the pipeline.
    Interprets user intent so the orchestrator knows which agents to invoke.
    """

    def route(self, user_message: str) -> RouterDecision:
        """
        Parse user message into a structured RouterDecision.

        Args:
            user_message: Raw text from the user

        Returns:
            RouterDecision with intent and extracted params
        """
        raw = chat(ROUTER_SYSTEM, user_message)

        try:
            data = json.loads(raw)
            return RouterDecision(
                intent=IntentType(data.get("intent", "unknown")),
                response_mode=data.get("response_mode", "pipeline"),
                confidence=float(data.get("confidence", 0.5)),
                reasoning=data.get("reasoning", ""),
                to=data.get("to"),
                subject=data.get("subject"),
                body=data.get("body"),
                event_summary=data.get("event_summary"),
                event_date=data.get("event_date"),
                event_start=data.get("event_start"),
                event_end=data.get("event_end"),
                direct_response=data.get("direct_response", ""),
            )
        except Exception:
            # Safe fallback
            return RouterDecision(
                intent=IntentType.UNKNOWN,
                confidence=0.0,
                reasoning="Routing failed, defaulting to unknown intent"
            )