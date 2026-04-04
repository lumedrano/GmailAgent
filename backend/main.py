# """
# main.py — FastAPI API layer.
# Routes are thin. All logic in orchestrator.py.
# """

# import os
# import json
# from typing import AsyncGenerator
# from fastapi import FastAPI, HTTPException
# from fastapi.middleware.cors import CORSMiddleware
# from fastapi.responses import StreamingResponse
# from pydantic import BaseModel
# from dotenv import load_dotenv
# import uvicorn

# from google.oauth2 import id_token
# from google.auth.transport import requests as google_requests

# from auth.auth_service import get_user_credentials, revoke_user_credentials
# from orchestrator import EmailOrchestrator
# from agents.llm_client import chat_stream

# load_dotenv()

# CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")

# app = FastAPI()

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )


# # ─────────────────────────────────────────────
# # Request Models
# # ─────────────────────────────────────────────

# class LoginRequest(BaseModel):
#     id_token: str

# class LogoutRequest(BaseModel):
#     user_email: str

# class ChatRequest(BaseModel):
#     user_email: str
#     user_name: str = ""
#     message: str = ""

# class SendDraftRequest(BaseModel):
#     user_email: str
#     email_id: str
#     edited_draft: str | None = None
#     user_name: str = ""

# class CreateEventRequest(BaseModel):
#     user_email: str
#     source_email_id: str
#     overrides: dict = {}


# # ─────────────────────────────────────────────
# # Auth
# # ─────────────────────────────────────────────

# @app.post("/login")
# def login(req: LoginRequest):
#     try:
#         idinfo = id_token.verify_oauth2_token(
#             req.id_token, google_requests.Request(), CLIENT_ID
#         )
#         user_email = idinfo["email"]
#         user_name = idinfo.get("name", "")
#         get_user_credentials(user_email)
#         return {"message": f"Authenticated as {user_email}", "email": user_email, "name": user_name}
#     except ValueError:
#         raise HTTPException(status_code=400, detail="Invalid token")
#     except Exception as e:
#         import traceback
#         traceback.print_exc()
#         raise HTTPException(status_code=500, detail=str(e))


# @app.post("/logout")
# def logout(req: LogoutRequest):
#     try:
#         revoke_user_credentials(req.user_email)
#         return {"message": f"Logged out {req.user_email}"}
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))


# # ─────────────────────────────────────────────
# # Non-streaming chat (fallback)
# # ─────────────────────────────────────────────

# @app.post("/chat")
# def chat(req: ChatRequest):
#     try:
#         orchestrator = EmailOrchestrator(user_email=req.user_email, user_name=req.user_name)
#         state = orchestrator.run(user_message=req.message)

#         response_text = state.direct_response or state.digest or "Done."

#         return {
#             "response": response_text,
#             "steps": [s.model_dump() for s in state.steps],
#             "intent": state.router_decision.intent.value if state.router_decision else "unknown"
#         }
#     except Exception as e:
#         import traceback
#         traceback.print_exc()
#         raise HTTPException(status_code=500, detail=str(e))


# # ─────────────────────────────────────────────
# # Streaming chat — main endpoint used by frontend
# # ─────────────────────────────────────────────

# @app.post("/chat/stream")
# async def chat_streaming(req: ChatRequest):
#     """
#     SSE streaming endpoint. Event flow:
#       1. {"type": "steps", "steps": [...], "intent": "..."}  — tool chips
#       2. {"type": "token", "text": "..."}                    — one token at a time
#       3. {"type": "done"}                                    — stream complete
#       4. {"type": "error", "message": "..."}                 — on failure

#     The full pipeline (routing, classification, drafting) runs blocking first.
#     Only the final response text is streamed token by token via Ollama.
#     """

#     async def event_stream() -> AsyncGenerator[str, None]:
#         try:
#             # Run full pipeline — agents need complete structured responses
#             orchestrator = EmailOrchestrator(
#                 user_email=req.user_email,
#                 user_name=req.user_name
#             )
#             state = orchestrator.run(user_message=req.message)

#             # 1. Send step logs so tool chips render immediately
#             yield f"data: {json.dumps({'type': 'steps', 'steps': [s.model_dump() for s in state.steps], 'intent': state.router_decision.intent.value if state.router_decision else 'unknown'})}\n\n"

#             # 2. Stream the final response
#             ECHO_SYSTEM = (
#                 "You are Echo, a helpful email and calendar assistant. "
#                 "Present the following information naturally and concisely. "
#                 "Use markdown formatting where appropriate."
#             )

#             if state.direct_response and isinstance(state.direct_response, str):
#                 prompt = state.direct_response
#             elif state.digest:
#                 prompt = _format_digest(state.digest)
#             else:
#                 prompt = "Say: Done."

#             for token in chat_stream(ECHO_SYSTEM, prompt):
#                 yield f"data: {json.dumps({'type': 'token', 'text': token})}\n\n"

#             # 3. Done
#             yield f"data: {json.dumps({'type': 'done'})}\n\n"

#         except Exception as e:
#             import traceback
#             traceback.print_exc()
#             yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

#     return StreamingResponse(
#         event_stream(),
#         media_type="text/event-stream",
#         headers={
#             "Cache-Control": "no-cache",
#             "X-Accel-Buffering": "no",
#             "Connection": "keep-alive",
#         }
#     )


# def _format_digest(digest: dict) -> str:
#     """Format digest dict into plain text for the streaming LLM prompt."""
#     out = ""
#     if digest.get("briefing"):
#         out += f"{digest['briefing']}\n\n"
#     if digest.get("needs_action_today"):
#         out += f"Needs action today ({len(digest['needs_action_today'])}):\n"
#         for e in digest["needs_action_today"]:
#             out += f"- {e.get('subject')} from {e.get('from')}: {e.get('action', '')}"
#             if e.get("has_draft"):
#                 out += " (draft ready)"
#             out += "\n"
#         out += "\n"
#     if digest.get("fyi_this_week"):
#         out += f"FYI this week ({len(digest['fyi_this_week'])}):\n"
#         for e in digest["fyi_this_week"]:
#             out += f"- {e.get('subject')} from {e.get('from')}: {e.get('summary', '')}\n"
#         out += "\n"
#     if digest.get("calendar_proposals"):
#         out += f"Meeting requests ({len(digest['calendar_proposals'])}):\n"
#         for p in digest["calendar_proposals"]:
#             out += f"- {p.get('proposed_summary')} on {p.get('proposed_date', 'TBD')}"
#             if p.get("conflict"):
#                 out += " (conflict)"
#             out += "\n"
#         out += "\n"
#     if digest.get("ignored"):
#         out += f"{len(digest['ignored'])} emails ignored (newsletters/automated)\n"
#     return out.strip()


# # ─────────────────────────────────────────────
# # Pipeline routes
# # ─────────────────────────────────────────────

# @app.post("/pipeline/send-draft")
# def send_draft(req: SendDraftRequest):
#     try:
#         orchestrator = EmailOrchestrator(user_email=req.user_email, user_name=req.user_name)
#         state = orchestrator.run("check my emails")
#         result = orchestrator.approve_and_send_draft(state, req.email_id, req.edited_draft)
#         return result
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))


# @app.post("/pipeline/create-event")
# def create_event(req: CreateEventRequest):
#     try:
#         orchestrator = EmailOrchestrator(user_email=req.user_email)
#         state = orchestrator.run("check my emails")
#         result = orchestrator.approve_calendar_event(state, req.source_email_id, req.overrides)
#         return result
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))


# if __name__ == "__main__":
#     uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)


"""
main.py — FastAPI API layer.
Routes are thin. All logic in orchestrator.py.
"""

import os
import json
from typing import AsyncGenerator
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from dotenv import load_dotenv
import uvicorn

from google.oauth2 import id_token
from google.auth.transport import requests as google_requests

from auth.auth_service import get_user_credentials, revoke_user_credentials, clear_session
from orchestrator import EmailOrchestrator
from agents.llm_client import chat_stream

load_dotenv()

CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─────────────────────────────────────────────
# Request Models
# ─────────────────────────────────────────────

class LoginRequest(BaseModel):
    id_token: str

class LogoutRequest(BaseModel):
    user_email: str

class ChatRequest(BaseModel):
    user_email: str
    user_name: str = ""
    message: str = ""

class SendDraftRequest(BaseModel):
    user_email: str
    email_id: str
    edited_draft: str | None = None
    user_name: str = ""

class CreateEventRequest(BaseModel):
    user_email: str
    source_email_id: str
    overrides: dict = {}


# ─────────────────────────────────────────────
# Auth
# ─────────────────────────────────────────────

@app.post("/login")
def login(req: LoginRequest):
    try:
        idinfo = id_token.verify_oauth2_token(
            req.id_token, google_requests.Request(), CLIENT_ID
        )
        user_email = idinfo["email"]
        user_name = idinfo.get("name", "")
        get_user_credentials(user_email)
        return {"message": f"Authenticated as {user_email}", "email": user_email, "name": user_name}
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid token")
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/logout")
def logout(req: LogoutRequest):
    try:
        revoke_user_credentials(req.user_email)
        clear_session(req.user_email)
        return {"message": f"Logged out {req.user_email}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────
# Non-streaming chat (fallback)
# ─────────────────────────────────────────────

@app.post("/chat")
def chat(req: ChatRequest):
    try:
        orchestrator = EmailOrchestrator(user_email=req.user_email, user_name=req.user_name)
        state = orchestrator.run(user_message=req.message)

        response_text = state.direct_response or state.digest or "Done."

        return {
            "response": response_text,
            "steps": [s.model_dump() for s in state.steps],
            "intent": state.router_decision.intent.value if state.router_decision else "unknown"
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────
# Streaming chat — main endpoint used by frontend
# ─────────────────────────────────────────────

@app.post("/chat/stream")
async def chat_streaming(req: ChatRequest):
    """
    SSE streaming endpoint. Event flow:
      1. {"type": "steps", "steps": [...], "intent": "..."}  — tool chips
      2. {"type": "token", "text": "..."}                    — one token at a time
      3. {"type": "done"}                                    — stream complete
      4. {"type": "error", "message": "..."}                 — on failure

    The full pipeline (routing, classification, drafting) runs blocking first.
    Only the final response text is streamed token by token via Ollama.
    """

    async def event_stream() -> AsyncGenerator[str, None]:
        try:
            # Run full pipeline — agents need complete structured responses
            orchestrator = EmailOrchestrator(
                user_email=req.user_email,
                user_name=req.user_name
            )
            state = orchestrator.run(user_message=req.message)

            # 1. Send step logs so tool chips render immediately
            yield f"data: {json.dumps({'type': 'steps', 'steps': [s.model_dump() for s in state.steps], 'intent': state.router_decision.intent.value if state.router_decision else 'unknown'})}\n\n"

            # 2. Stream the final response
            ECHO_SYSTEM = (
                "You are Echo, a helpful email and calendar assistant. "
                "Present the following information naturally and concisely. "
                "Use markdown formatting where appropriate."
            )

            if state.direct_response and isinstance(state.direct_response, str):
                prompt = state.direct_response
            elif state.digest:
                prompt = _format_digest(state.digest)
            else:
                prompt = "Say: Done."

            for token in chat_stream(ECHO_SYSTEM, prompt):
                yield f"data: {json.dumps({'type': 'token', 'text': token})}\n\n"

            # 3. Done
            yield f"data: {json.dumps({'type': 'done'})}\n\n"

        except Exception as e:
            import traceback
            traceback.print_exc()
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        }
    )


def _format_digest(digest: dict) -> str:
    """Format digest dict into plain text for the streaming LLM prompt."""
    out = ""
    if digest.get("briefing"):
        out += f"{digest['briefing']}\n\n"
    if digest.get("needs_action_today"):
        out += f"Needs action today ({len(digest['needs_action_today'])}):\n"
        for e in digest["needs_action_today"]:
            out += f"- {e.get('subject')} from {e.get('from')}: {e.get('action', '')}"
            if e.get("has_draft"):
                out += " (draft ready)"
            out += "\n"
        out += "\n"
    if digest.get("fyi_this_week"):
        out += f"FYI this week ({len(digest['fyi_this_week'])}):\n"
        for e in digest["fyi_this_week"]:
            out += f"- {e.get('subject')} from {e.get('from')}: {e.get('summary', '')}\n"
        out += "\n"
    if digest.get("calendar_proposals"):
        out += f"Meeting requests ({len(digest['calendar_proposals'])}):\n"
        for p in digest["calendar_proposals"]:
            out += f"- {p.get('proposed_summary')} on {p.get('proposed_date', 'TBD')}"
            if p.get("conflict"):
                out += " (conflict)"
            out += "\n"
        out += "\n"
    if digest.get("ignored"):
        out += f"{len(digest['ignored'])} emails ignored (newsletters/automated)\n"
    return out.strip()


# ─────────────────────────────────────────────
# Pipeline routes
# ─────────────────────────────────────────────

@app.post("/pipeline/send-draft")
def send_draft(req: SendDraftRequest):
    try:
        orchestrator = EmailOrchestrator(user_email=req.user_email, user_name=req.user_name)
        state = orchestrator.run("check my emails")
        result = orchestrator.approve_and_send_draft(state, req.email_id, req.edited_draft)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/pipeline/create-event")
def create_event(req: CreateEventRequest):
    try:
        orchestrator = EmailOrchestrator(user_email=req.user_email)
        state = orchestrator.run("check my emails")
        result = orchestrator.approve_calendar_event(state, req.source_email_id, req.overrides)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)