"""
main.py — Flask API layer.
Routes are thin. All logic in orchestrator.py.
"""

import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests

from auth.auth_service import get_user_credentials, revoke_user_credentials
from orchestrator import EmailOrchestrator

load_dotenv()

CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")

app = Flask(__name__)
CORS(app, origins=["http://localhost:3000", "http://127.0.0.1:3000"])


# ─────────────────────────────────────────────
# Auth
# ─────────────────────────────────────────────

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    id_token_str = data.get("id_token")

    if not id_token_str:
        return jsonify({"error": "ID token is required"}), 400

    try:
        idinfo = id_token.verify_oauth2_token(
            id_token_str, google_requests.Request(), CLIENT_ID
        )
        user_email = idinfo['email']
        user_name = idinfo.get('name', '')
        get_user_credentials(user_email)
        return jsonify({"message": f"Authenticated as {user_email}", "email": user_email, "name": user_name})
    except ValueError:
        return jsonify({"error": "Invalid token"}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/logout', methods=['POST'])
def logout():
    data = request.get_json()
    user_email = data.get("user_email")
    if not user_email:
        return jsonify({"error": "user_email required"}), 400
    try:
        revoke_user_credentials(user_email)
        return jsonify({"message": f"Logged out {user_email}"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ─────────────────────────────────────────────
# Main chat route — single entry point
# ─────────────────────────────────────────────

@app.route('/chat', methods=['POST'])
def chat():
    """
    Universal chat endpoint.
    Accepts any natural language message — router agent decides what to do.
    Returns response + steps (tool status chips) for the frontend.
    """
    data = request.get_json()
    user_email = data.get("user_email")
    user_name = data.get("user_name", "")
    message = data.get("message", "")

    if not user_email:
        return jsonify({"error": "user_email required"}), 400

    try:
        orchestrator = EmailOrchestrator(user_email=user_email, user_name=user_name)
        state = orchestrator.run(user_message=message)

        # Build response text — prefer direct_response, fall back to digest
        if state.direct_response:
            response_text = state.direct_response
        elif state.digest:
            response_text = state.digest
        else:
            response_text = "Done."

        return jsonify({
            "response": response_text,
            "steps": [s.model_dump() for s in state.steps],
            "intent": state.router_decision.intent.value if state.router_decision else "unknown"
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


# ─────────────────────────────────────────────
# Pipeline sub-routes (approval actions)
# ─────────────────────────────────────────────

@app.route('/pipeline/send-draft', methods=['POST'])
def send_draft():
    data = request.get_json()
    user_email = data.get("user_email")
    email_id = data.get("email_id")
    edited_draft = data.get("edited_draft")
    user_name = data.get("user_name", "")

    if not user_email or not email_id:
        return jsonify({"error": "user_email and email_id required"}), 400

    try:
        orchestrator = EmailOrchestrator(user_email=user_email, user_name=user_name)
        state = orchestrator.run("check my emails")
        result = orchestrator.approve_and_send_draft(state, email_id, edited_draft)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/pipeline/create-event', methods=['POST'])
def create_event():
    data = request.get_json()
    user_email = data.get("user_email")
    source_email_id = data.get("source_email_id")
    overrides = data.get("overrides", {})

    if not user_email or not source_email_id:
        return jsonify({"error": "user_email and source_email_id required"}), 400

    try:
        orchestrator = EmailOrchestrator(user_email=user_email)
        state = orchestrator.run("check my emails")
        result = orchestrator.approve_calendar_event(state, source_email_id, overrides)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True)