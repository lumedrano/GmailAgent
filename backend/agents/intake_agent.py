"""
agents/intake_agent.py
The only agent that touches Gmail directly.
Fetches raw emails and packages them for the pipeline.
"""

from tools.gmail_tools import GmailTools


class IntakeAgent:
    """
    Intake Agent — the entry point of the pipeline.

    Responsibilities:
    - Fetch unread emails from Gmail
    - Structure them into a consistent format for downstream agents
    - Mark emails as read after processing (optional, configurable)

    Does NOT classify, draft, or summarize. Those are other agents' jobs.
    """

    def __init__(self, gmail_service, mark_read_after: bool = False):
        self.tools = GmailTools(service=gmail_service)
        self.mark_read_after = mark_read_after

    def fetch(self, max_results: int = 10) -> list[dict]:
        """
        Fetch unread emails and return structured list.

        Returns:
            List of email dicts ready for classifier agent
        """
        emails = self.tools.get_unread_emails(max_results=max_results)

        if not emails:
            return []

        if self.mark_read_after:
            for email in emails:
                self.tools.mark_as_read(email['id'])

        return emails

    def send(self, to: str, subject: str, body: str) -> dict:
        """Delegate send to GmailTools."""
        return self.tools.send_email(to, subject, body)

    def reply(self, email: dict, reply_text: str) -> dict:
        """Delegate reply to GmailTools."""
        return self.tools.reply_to_email(email, reply_text)