"""
agents/calendar_agent.py
Handles emails with scheduling intent.
Checks calendar for conflicts and proposes event details — never creates without approval.
"""

import json
from agents.llm_client import chat
from tools.calendar_tools import CalendarTools

CALENDAR_SYSTEM = """You are a calendar assistant. Given an email with scheduling content and a list of existing calendar events, extract proposed meeting details.

Return a JSON object with exactly these fields:
{
  "proposed_summary": "event title",
  "proposed_date": "YYYY-MM-DD or null if unclear",
  "proposed_start": "HH:MM in 24h format or null if unclear",
  "proposed_end": "HH:MM in 24h format or null if unclear",
  "proposed_timezone": "timezone string e.g. America/Chicago",
  "notes": "any relevant context from the email",
  "conflict": true | false,
  "conflict_details": "description of conflict if any, else null"
}

Return ONLY the JSON object, no markdown.
"""


class CalendarAgent:
    """
    Calendar Agent — processes scheduling intent from emails.

    Input:  email dict + classification + gcal_service
    Output: proposed event dict (not created, awaiting approval)
    """

    def __init__(self, gcal_service):
        self.tools = CalendarTools(service=gcal_service)

    def handle(self, email: dict, classification: dict) -> dict:
        """
        Extract scheduling details from email and check for conflicts.

        Args:
            email: Raw email dict
            classification: Classification dict from ClassifierAgent

        Returns:
            Proposed event dict with conflict info
        """
        # Pull upcoming events to check for conflicts
        upcoming = self.tools.list_events(max_results=20)
        events_text = json.dumps(upcoming, indent=2) if upcoming else "No upcoming events."

        prompt = f"""
Email with scheduling intent:

From: {email.get('from', '')}
Subject: {email.get('subject', '')}
Body:
{email.get('body', email.get('snippet', ''))}

Existing calendar events for context:
{events_text}

Extract the proposed meeting details and check for conflicts.
        """.strip()

        raw = chat(CALENDAR_SYSTEM, prompt)

        try:
            proposal = json.loads(raw)
        except json.JSONDecodeError:
            proposal = {
                "proposed_summary": email.get('subject', 'Meeting'),
                "proposed_date": None,
                "proposed_start": None,
                "proposed_end": None,
                "proposed_timezone": "America/Chicago",
                "notes": email.get('snippet', ''),
                "conflict": False,
                "conflict_details": None
            }

        # Attach source email info
        proposal['source_email_id'] = email.get('id')
        proposal['from'] = email.get('from')

        return proposal

    def create_approved_event(self, proposal: dict) -> dict:
        """
        Create a calendar event once the user approves a proposal.

        Args:
            proposal: The proposal dict returned from handle()
                      with date/time filled in by user if needed

        Returns:
            {'success': bool, 'event_id': str, 'link': str}
        """
        date = proposal.get('proposed_date')
        start = proposal.get('proposed_start')
        end = proposal.get('proposed_end')

        if not date or not start or not end:
            return {'success': False, 'error': 'Missing date or time — needs user input'}

        start_dt = f"{date}T{start}:00"
        end_dt = f"{date}T{end}:00"

        return self.tools.create_event(
            summary=proposal.get('proposed_summary', 'Meeting'),
            start_datetime=start_dt,
            end_datetime=end_dt,
            timezone=proposal.get('proposed_timezone', 'America/Chicago'),
            description=proposal.get('notes')
        )