"""
tools/calendar_tools.py
Pure Google Calendar API wrappers. No Phi dependencies.
"""

from datetime import datetime, timezone
from typing import Optional


class CalendarTools:
    def __init__(self, service):
        self.service = service

    def list_events(self, calendar_id: str = 'primary', max_results: int = 10) -> list[dict]:
        """
        List upcoming calendar events.

        Returns:
            List of event dicts with keys: id, summary, start, end, description
        """
        try:
            now = datetime.now(timezone.utc).isoformat()
            result = self.service.events().list(
                calendarId=calendar_id,
                timeMin=now,
                maxResults=max_results,
                singleEvents=True,
                orderBy='startTime'
            ).execute()

            events = result.get('items', [])
            return [
                {
                    'id': e.get('id'),
                    'summary': e.get('summary', 'No Title'),
                    'start': e['start'].get('dateTime', e['start'].get('date')),
                    'end': e['end'].get('dateTime', e['end'].get('date')),
                    'description': e.get('description', '')
                }
                for e in events
            ]
        except Exception as e:
            return [{'error': str(e)}]

    def create_event(
        self,
        summary: str,
        start_datetime: str,
        end_datetime: str,
        timezone: str = 'America/Chicago',
        description: Optional[str] = None
    ) -> dict:
        """
        Create a calendar event.

        Args:
            summary: Event title
            start_datetime: ISO format e.g. '2025-06-22T15:00:00'
            end_datetime: ISO format
            timezone: Timezone string
            description: Optional notes

        Returns:
            {'success': bool, 'event_id': str, 'link': str} or {'success': False, 'error': str}
        """
        try:
            event = {
                'summary': summary,
                'start': {'dateTime': start_datetime, 'timeZone': timezone},
                'end': {'dateTime': end_datetime, 'timeZone': timezone},
            }
            if description:
                event['description'] = description

            created = self.service.events().insert(
                calendarId='primary', body=event
            ).execute()

            return {
                'success': True,
                'event_id': created.get('id'),
                'link': created.get('htmlLink', '')
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}

    def delete_event(self, event_id: str) -> dict:
        """
        Delete a calendar event by ID.

        Returns:
            {'success': bool}
        """
        try:
            self.service.events().delete(
                calendarId='primary', eventId=event_id
            ).execute()
            return {'success': True}
        except Exception as e:
            return {'success': False, 'error': str(e)}

    def check_conflicts(self, start_datetime: str, end_datetime: str) -> list[dict]:
        """
        Check if any existing events overlap a proposed time window.
        Useful for calendar agent to surface conflicts before creating.

        Returns:
            List of conflicting events (empty if none)
        """
        try:
            result = self.service.freebusy().query(body={
                'timeMin': start_datetime,
                'timeMax': end_datetime,
                'items': [{'id': 'primary'}]
            }).execute()

            busy = result.get('calendars', {}).get('primary', {}).get('busy', [])
            return busy  # List of {'start': ..., 'end': ...} blocks
        except Exception as e:
            return [{'error': str(e)}]