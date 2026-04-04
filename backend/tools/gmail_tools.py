"""
tools/gmail_tools.py
Pure Gmail API wrappers. Stateless — no caching on instance.
Email data is returned and managed by the pipeline context in orchestrator.py.
"""

import base64
from email.mime.text import MIMEText
from typing import Optional


class GmailTools:
    def __init__(self, service):
        self.service = service

    def get_unread_emails(self, max_results: int = 10) -> list[dict]:
        """
        Fetch unread, non-promotional emails.

        Returns:
            List of email dicts with keys: id, thread_id, from, subject, snippet, body
        """
        results = self.service.users().messages().list(
            userId='me',
            labelIds=['UNREAD'],
            q='-category:promotions -category:social',
            maxResults=max_results
        ).execute()

        messages = results.get('messages', [])
        if not messages:
            return []

        emails = []
        for idx, msg in enumerate(messages, 1):
            msg_data = self.service.users().messages().get(
                userId='me', id=msg['id'], format='full'
            ).execute()

            headers = msg_data['payload']['headers']
            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), '')
            sender = next((h['value'] for h in headers if h['name'] == 'From'), '')
            snippet = msg_data.get('snippet', '')

            # Extract plain text body
            body = ''
            parts = msg_data['payload'].get('parts', [])
            if parts:
                for part in parts:
                    if part['mimeType'] == 'text/plain' and 'data' in part.get('body', {}):
                        body = base64.urlsafe_b64decode(
                            part['body']['data']
                        ).decode('utf-8', errors='ignore')
                        break
            elif 'data' in msg_data['payload'].get('body', {}):
                # Single part email
                body = base64.urlsafe_b64decode(
                    msg_data['payload']['body']['data']
                ).decode('utf-8', errors='ignore')

            emails.append({
                'index': idx,
                'id': msg['id'],
                'thread_id': msg_data.get('threadId', msg['id']),
                'from': sender,
                'subject': subject,
                'snippet': snippet,
                'body': body
            })

        return emails

    def send_email(self, to: str, subject: str, body: str) -> dict:
        """
        Send a new email.

        Returns:
            {'success': bool, 'message': str}
        """
        try:
            message = MIMEText(body)
            message['To'] = to
            message['Subject'] = subject
            raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
            self.service.users().messages().send(
                userId='me', body={'raw': raw}
            ).execute()
            return {'success': True, 'message': f'Email sent to {to}'}
        except Exception as e:
            return {'success': False, 'message': str(e)}

    def reply_to_email(self, email: dict, reply_text: str) -> dict:
        """
        Reply to an email.

        Args:
            email: Email dict (from get_unread_emails)
            reply_text: Reply content

        Returns:
            {'success': bool, 'message': str}
        """
        try:
            reply = MIMEText(reply_text)
            reply['To'] = email['from']
            reply['Subject'] = f"Re: {email['subject']}"
            reply['References'] = email['id']
            reply['In-Reply-To'] = email['id']

            raw = base64.urlsafe_b64encode(reply.as_bytes()).decode()
            self.service.users().messages().send(
                userId='me',
                body={'raw': raw, 'threadId': email['thread_id']}
            ).execute()
            return {'success': True, 'message': f"Reply sent to {email['from']}"}
        except Exception as e:
            return {'success': False, 'message': str(e)}

    def mark_as_read(self, email_id: str) -> dict:
        """Mark an email as read after processing."""
        try:
            self.service.users().messages().modify(
                userId='me',
                id=email_id,
                body={'removeLabelIds': ['UNREAD']}
            ).execute()
            return {'success': True}
        except Exception as e:
            return {'success': False, 'message': str(e)}