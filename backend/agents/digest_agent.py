"""
agents/digest_agent.py
Synthesizes all pipeline results into a ranked daily briefing.
Pure LLM reasoning — no tools needed.
"""

import json
from agents.llm_client import chat

DIGEST_SYSTEM = """You are a personal assistant creating a concise daily email briefing.

Given a list of processed emails with their classifications, drafts, and calendar proposals,
produce a clear prioritized briefing.

Format your response as JSON with this structure:
{
  "needs_action_today": [
    {
      "email_index": 1,
      "from": "sender",
      "subject": "subject",
      "summary": "what it is",
      "action": "what the user needs to do",
      "has_draft": true | false
    }
  ],
  "fyi_this_week": [
    {
      "email_index": 2,
      "from": "sender", 
      "subject": "subject",
      "summary": "one line"
    }
  ],
  "ignored": [
    {
      "email_index": 3,
      "reason": "newsletter / automated / no action needed"
    }
  ],
  "calendar_proposals": [
    {
      "from": "sender",
      "proposed_summary": "event title",
      "proposed_date": "date",
      "conflict": true | false
    }
  ],
  "briefing": "2-3 sentence plain English summary of what needs attention today"
}

Return ONLY the JSON object, no markdown.
"""


class DigestAgent:
    """
    Digest Agent — produces the final briefing from the full pipeline context.

    Input:  complete pipeline_context dict
    Output: structured briefing dict
    """

    def summarize(self, context: dict) -> dict:
        """
        Generate a daily digest from the pipeline context.

        Args:
            context: Pipeline context dict containing:
                - raw_emails: list of email dicts
                - classifications: list of classification dicts
                - drafts: list of draft dicts
                - calendar_proposals: list of proposal dicts

        Returns:
            Structured briefing dict
        """
        emails = context.get('raw_emails', [])
        classifications = context.get('classifications', [])
        drafts = context.get('drafts', [])
        proposals = context.get('calendar_proposals', [])

        if not emails:
            return {
                "needs_action_today": [],
                "fyi_this_week": [],
                "ignored": [],
                "calendar_proposals": [],
                "briefing": "No unread emails found."
            }

        # Build a combined view for the LLM
        draft_email_ids = {d['email_id'] for d in drafts}
        combined = []
        for i, (email, label) in enumerate(zip(emails, classifications)):
            combined.append({
                "index": email.get('index', i + 1),
                "from": email.get('from'),
                "subject": email.get('subject'),
                "summary": label.get('summary'),
                "urgency": label.get('urgency'),
                "category": label.get('category'),
                "requires_reply": label.get('requires_reply'),
                "has_scheduling_intent": label.get('has_scheduling_intent'),
                "has_draft": email.get('id') in draft_email_ids
            })

        prompt = f"""
Processed emails:
{json.dumps(combined, indent=2)}

Calendar proposals:
{json.dumps(proposals, indent=2) if proposals else "None"}

Generate the daily briefing.
        """.strip()

        raw = chat(DIGEST_SYSTEM, prompt)

        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {
                "needs_action_today": [],
                "fyi_this_week": [],
                "ignored": [],
                "calendar_proposals": [],
                "briefing": raw  # Return raw text as fallback
            }