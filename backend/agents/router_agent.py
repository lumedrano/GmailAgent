# """
# agents/router_agent.py
# Interprets the user's raw message and decides which pipeline to run.
# Replaces brittle keyword matching in the frontend and /chat route.
# """

# import json
# from models.models import RouterDecision, IntentType
# from agents.llm_client import chat

# ROUTER_SYSTEM = """You are a routing agent for a personal email and calendar assistant.

# Given a user's message, determine their intent and extract any relevant parameters.

# Return a JSON object with exactly these fields:
# {
#   "intent": one of: "check_email" | "send_email" | "reply_email" | "create_event" | "list_events" | "delete_event" | "unknown",
#   "response_mode": one of: "pipeline" | "direct" | "guardrail",
#   "confidence": float between 0 and 1,
#   "reasoning": "one sentence explaining your decision",
#   "to": "email address if sending/replying, else null",
#   "subject": "email subject if sending, else null",
#   "body": "email body if sending, else null",
#   "event_summary": "event title if creating an event, else null",
#   "event_date": "YYYY-MM-DD if mentioned, else null",
#   "event_start": "HH:MM in 24h if mentioned, else null",
#   "event_end": "HH:MM in 24h if mentioned, else null",
#   "direct_response": "A helpful response if no pipeline is needed, else null",
# }

# Examples:
# - "check my emails" → check_email
# - "what's in my inbox" → check_email
# - "send an email to bob@example.com about the meeting" → send_email
# - "reply to the email from Sarah" → reply_email
# - "create a meeting with John tomorrow at 2pm" → create_event
# - "schedule a call for Friday 3-4pm" → create_event
# - "show my calendar" → list_events
# - "what do I have this week" → list_events
# - "delete the 3pm event" → delete_event

# Rules:
# - Use "pipeline" when the request maps to an email/calendar action.
# - Use "direct" for:
#   - greetings ("hi", "hello")
#   - small talk
#   - general questions ("what can you do?")
# - Use "guardrail" for:
#   - unsafe requests
#   - unrelated domains (e.g. "write me malware", "hack gmail")
#   - anything outside assistant scope

# - If response_mode is "direct", you MUST provide a helpful natural language reply in "direct_response".
# - If response_mode is "guardrail", provide a polite refusal in "direct_response".

# Return ONLY the JSON object, no markdown.
# """


# class RouterAgent:
#     """
#     Router Agent — the first agent in the pipeline.
#     Interprets user intent so the orchestrator knows which agents to invoke.
#     """

#     def route(self, user_message: str) -> RouterDecision:
#         """
#         Parse user message into a structured RouterDecision.

#         Args:
#             user_message: Raw text from the user

#         Returns:
#             RouterDecision with intent and extracted params
#         """
#         raw = chat(ROUTER_SYSTEM, user_message)

#         try:
#             data = json.loads(raw)
#             return RouterDecision(
#                 intent=IntentType(data.get("intent", "unknown")),
#                 response_mode=data.get("response_mode", "pipeline"),
#                 confidence=float(data.get("confidence", 0.5)),
#                 reasoning=data.get("reasoning", ""),
#                 to=data.get("to"),
#                 subject=data.get("subject"),
#                 body=data.get("body"),
#                 event_summary=data.get("event_summary"),
#                 event_date=data.get("event_date"),
#                 event_start=data.get("event_start"),
#                 event_end=data.get("event_end"),
#                 direct_response=data.get("direct_response", ""),
#             )
#         except Exception:
#             # Safe fallback
#             return RouterDecision(
#                 intent=IntentType.UNKNOWN,
#                 confidence=0.0,
#                 reasoning="Routing failed, defaulting to unknown intent"
#             )


"""
agents/router_agent.py
Interprets user intent using conversation history for context resolution.
"""

import json
from models.models import RouterDecision, IntentType, ConversationMessage
from agents.llm_client import chat

ROUTER_SYSTEM = """You are a routing agent for a personal email and calendar assistant.

You have access to recent conversation history. Use it to resolve references like 
"reply to that", "send it", "yes go ahead", "looks good" etc.

Given the user's message and conversation history, determine intent and extract parameters.

Return a JSON object with exactly these fields:
{
  "intent": one of: "check_email" | "send_email" | "reply_email" | "create_event" | "list_events" | "delete_event" | "approve_draft" | "unknown",
  "response_mode": one of: "pipeline" | "direct" | "guardrail",
  "confidence": float between 0 and 1,
  "reasoning": "one sentence explaining your decision",
  "to": "email address if sending/replying, else null",
  "subject": "email subject if sending, else null",
  "body": "email body content if provided by user, else null",
  "event_summary": "event title if creating an event, else null",
  "event_date": "YYYY-MM-DD if mentioned, else null",
  "event_start": "HH:MM in 24h if mentioned, else null",
  "event_end": "HH:MM in 24h if mentioned, else null",
  "referenced_sender": "name or email of person user is referring to (from history), else null",
  "direct_response": "helpful reply if response_mode is direct or guardrail, else null"
}

Intent rules:
- "check_email": user wants to see/read emails
- "reply_email": user wants to reply to an email (may reference history)
- "send_email": user wants to send a NEW email
- "approve_draft": user is approving/confirming a draft that was shown to them
  Examples: "yes send it", "looks good", "go ahead", "send that", "that's fine"
- "create_event": user wants to add something to calendar
- "list_events": user wants to see calendar

Response mode rules:
- "pipeline": maps to an email/calendar action
- "direct": greetings, small talk, general questions
- "guardrail": unsafe or out-of-scope requests

If the user says something like "reply to luigi" and history shows Luigi's email was in the last digest,
extract referenced_sender as "luigi" so the orchestrator can match it to the right email.

Return ONLY the JSON object, no markdown.
"""


class RouterAgent:
    def route(self, user_message: str, history: list[ConversationMessage] = None) -> RouterDecision:
        """
        Parse user message into RouterDecision, using history for context.
        """
        # Build context string from recent history
        history_text = ""
        if history:
            recent = history[-6:]  # last 3 turns (user + assistant each)
            history_text = "\n".join(
                f"{m.role.upper()}: {m.content[:300]}"  # truncate long messages
                for m in recent
            )

        prompt = f"""Conversation history (most recent):
{history_text if history_text else "(no prior conversation)"}

Current user message: {user_message}"""

        raw = chat(ROUTER_SYSTEM, prompt)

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
                direct_response=data.get("direct_response"),
                referenced_email_from=data.get("referenced_sender"),
            )
        except Exception:
            return RouterDecision(
                intent=IntentType.UNKNOWN,
                confidence=0.0,
                reasoning="Routing failed"
            )