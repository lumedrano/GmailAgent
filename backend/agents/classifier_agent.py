"""
agents/classifier_agent.py
Pure LLM reasoning — no tools, no API calls.
Takes a raw email, returns a structured classification label.
"""

import json
from agents.llm_client import chat

CLASSIFIER_PROMPT = """You are an email classifier. Given an email, return a JSON object with exactly these fields:

{
  "urgency": "high" | "medium" | "low",
  "category": "work" | "personal" | "billing" | "newsletter" | "automated" | "other",
  "requires_reply": true | false,
  "has_scheduling_intent": true | false,
  "summary": "one sentence summary of what this email is about",
  "reason": "one sentence explaining your urgency + reply classification"
}

Rules:
- urgency "high": needs action today (deadlines, issues, direct questions from real people)
- urgency "medium": needs action this week
- urgency "low": FYI, no action needed
- requires_reply: true only if a real human is waiting for a response
- has_scheduling_intent: true if the email mentions meetings, calls, appointments, scheduling
- Return ONLY the JSON object, no markdown, no explanation
"""


class ClassifierAgent:
    """
    Classifier Agent — labels each email with structured metadata.

    Input:  raw email dict (from IntakeAgent)
    Output: classification dict merged into the email dict
    """

    def classify(self, email: dict) -> dict:
        """
        Classify a single email.

        Args:
            email: Dict with keys: from, subject, snippet, body

        Returns:
            Classification dict with urgency, category, requires_reply,
            has_scheduling_intent, summary, reason
        """
        email_text = f"""
From: {email.get('from', '')}
Subject: {email.get('subject', '')}
Body: {email.get('body', email.get('snippet', ''))}
        """.strip()

        raw = chat(CLASSIFIER_PROMPT, email_text)

        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            # Fallback if LLM adds extra text
            return {
                "urgency": "medium",
                "category": "other",
                "requires_reply": False,
                "has_scheduling_intent": False,
                "summary": email.get('snippet', ''),
                "reason": "Classification failed, defaulting to medium/no-reply"
            }

    def classify_batch(self, emails: list[dict]) -> list[dict]:
        """
        Classify a list of emails. Returns classifications in same order.
        """
        return [self.classify(email) for email in emails]