"""
agents/drafter_agent.py
Writes reply drafts for emails that require a response.
NEVER sends — only prepares drafts for user approval.
"""

from agents.llm_client import chat

DRAFTER_SYSTEM = """You are a professional email assistant drafting replies on behalf of the user.

Guidelines:
- Match the tone of the original email (casual reply to casual, formal to formal)
- Be concise — no padding or filler phrases like "I hope this email finds you well"
- Don't invent facts or commitments the user hasn't made
- If scheduling is involved, leave placeholders like [TIME] or [DATE] for the user to fill in
- Sign off naturally without over-formal closings unless the original was formal
- Return ONLY the reply body text, no subject line, no metadata
"""


class DrafterAgent:
    """
    Drafter Agent — prepares reply drafts for user approval.

    Input:  email dict + classification dict + optional user preferences
    Output: draft reply string (not sent, just prepared)
    """

    def __init__(self, user_name: str = "", user_context: str = ""):
        """
        Args:
            user_name: The user's name for sign-offs
            user_context: Optional context about the user's role/preferences
        """
        self.user_name = user_name
        self.user_context = user_context

    def draft(self, email: dict, classification: dict) -> dict:
        """
        Generate a reply draft for an email.

        Args:
            email: Raw email dict
            classification: Classification dict from ClassifierAgent

        Returns:
            {
                'email_id': str,
                'to': str,
                'subject': str,
                'draft': str,
                'urgency': str
            }
        """
        context_line = f"About the user: {self.user_context}" if self.user_context else ""
        sign_off = f"\n\n{self.user_name}" if self.user_name else ""

        prompt = f"""
{context_line}

Draft a reply to this email:

From: {email.get('from', '')}
Subject: {email.get('subject', '')}
Body:
{email.get('body', email.get('snippet', ''))}

Context: This email was classified as {classification.get('category', 'general')} 
with {classification.get('urgency', 'medium')} urgency.
Summary: {classification.get('summary', '')}

Write a reply that addresses the email appropriately.
        """.strip()

        llm_response = chat(DRAFTER_SYSTEM, prompt)
        draft_text = llm_response.strip()
        if self.user_name:
            draft_text += sign_off

        return {
            'email_id': email.get('id'),
            'thread_id': email.get('thread_id'),
            'to': email.get('from'),
            'subject': f"Re: {email.get('subject', '')}",
            'draft': draft_text,
            'urgency': classification.get('urgency', 'medium')
        }

    def draft_batch(self, emails: list[dict], classifications: list[dict]) -> list[dict]:
        """
        Draft replies for multiple emails that require replies.
        Filters to only those with requires_reply = True.
        """
        drafts = []
        for email, label in zip(emails, classifications):
            if label.get('requires_reply'):
                drafts.append(self.draft(email, label))
        return drafts