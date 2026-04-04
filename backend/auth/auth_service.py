"""
auth_service.py - Single source of truth for all Google OAuth credentials.
Stores tokens in MongoDB. No local token files.
"""

import os
import json
from pymongo import MongoClient
from dotenv import load_dotenv
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

load_dotenv()

# Combined scopes for Gmail + Calendar
SCOPES = [
    'https://mail.google.com/',
    'https://www.googleapis.com/auth/calendar',
    'https://www.googleapis.com/auth/calendar.events'
]

MONGO_URI = os.getenv("CONNECTION_STRING")
CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")

client = MongoClient(MONGO_URI)
db = client['Tokens']
tokens_collection = db['user_tokens']


def get_user_credentials(user_email: str) -> Credentials:
    """
    Get valid credentials for a user from MongoDB.
    Refreshes automatically if expired and saves back to Mongo.
    Only triggers OAuth flow if no token exists at all (first login).
    """
    user_token = tokens_collection.find_one({"user_email": user_email})
    creds = None

    if user_token:
        creds = Credentials.from_authorized_user_info(user_token['token'], SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            # Token exists but is expired — refresh silently
            creds.refresh(Request())
            # Save refreshed token back to Mongo
            tokens_collection.update_one(
                {"user_email": user_email},
                {"$set": {"token": json.loads(creds.to_json())}}
            )
        else:
            # No token at all — run OAuth flow (first login only)
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=8080, access_type="offline", prompt="consent")
            tokens_collection.update_one(
                {"user_email": user_email},
                {"$set": {"token": json.loads(creds.to_json())}},
                upsert=True
            )

    return creds


def get_services_for_user(user_email: str) -> tuple:
    """
    Build and return both Gmail and Calendar services for a user.
    This is the main entry point — all agents call this.

    Returns:
        (gmail_service, gcal_service)
    """
    creds = get_user_credentials(user_email)
    gmail = build('gmail', 'v1', credentials=creds)
    gcal = build('calendar', 'v3', credentials=creds)
    return gmail, gcal


def revoke_user_credentials(user_email: str):
    """Remove stored credentials for a user (logout)."""
    tokens_collection.delete_one({"user_email": user_email})