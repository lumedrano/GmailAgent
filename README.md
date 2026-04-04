# Echo — Multi-Agent Email & Calendar Assistant

A personal AI assistant built on a multi-agent orchestration pipeline. Handles email triage, smart drafting, and calendar management through natural language — no keyword matching, no hardcoded routing.

---

## Architecture

```
User message
     │
     ▼
┌─────────────┐     response_mode = "direct"    ┌──────────────────┐
│ RouterAgent │ ──────────────────────────────▶  │ Direct response  │
│             │     response_mode = "guardrail"  │ (no pipeline)    │
│  (LLM)      │ ──────────────────────────────▶  └──────────────────┘
└──────┬──────┘
       │ response_mode = "pipeline"
       ▼
  intent dispatch
       │
  ┌────┴────────────────┬─────────────────┬──────────────┐
  ▼                     ▼                 ▼              ▼
check_email          send_email       create_event   list_events
  │
  ▼
IntakeAgent  →  ClassifierAgent  →  DrafterAgent
                                 →  CalendarAgent
                                         │
                                         ▼
                                    DigestAgent
                                         │
                                         ▼
                                   PipelineState
                                  (returned to UI)
```

### Agent Roster

| Agent | Job | Tools |
|-------|-----|-------|
| `RouterAgent` | Interprets user message, decides intent + response mode | LLM only |
| `IntakeAgent` | Fetches emails, sends, replies | Gmail API |
| `ClassifierAgent` | Labels each email (urgency, category, requires_reply) | LLM only |
| `DrafterAgent` | Writes reply drafts for emails that need responses | LLM only |
| `CalendarAgent` | Extracts scheduling intent, creates/lists/deletes events | Google Calendar API |
| `DigestAgent` | Synthesizes all pipeline results into a daily briefing | LLM only |

---

## Router: Three Response Modes

The `RouterAgent` is the first agent called on every message. It returns one of three `response_mode` values:

**`pipeline`** — maps to an email or calendar action. The orchestrator dispatches to the appropriate sub-pipeline.

**`direct`** — no pipeline needed. For greetings, small talk, "what can you do?" questions. The router itself generates the reply via `direct_response`.

**`guardrail`** — out of scope or unsafe request. Returns a polite refusal immediately without touching any tools.

This means the orchestrator never runs a pipeline unnecessarily, and the frontend always gets a response — even for "hi".

---

## Pydantic State

Every pipeline run creates a single `PipelineState` object that flows through all agents:

```python
class PipelineState(BaseModel):
    user_email: str
    user_message: str
    router_decision: Optional[RouterDecision]   # what the router decided
    raw_emails: list[dict]                       # fetched by IntakeAgent
    processed_emails: list[ProcessedEmail]       # classified + drafted
    calendar_proposals: list[CalendarProposal]   # from CalendarAgent
    steps: list[StepLog]                         # shown as tool chips in UI
    digest: Optional[dict]                       # final briefing
    direct_response: Optional[str]               # for non-pipeline responses
```

`steps` is the log of every agent action — this is what powers the tool status chips in the frontend.

---

## File Structure

```
├── auth/
│   └── auth_service.py          # MongoDB token storage — single source of truth
│
├── agents/
│   ├── router_agent.py          # Intent classification + response mode
│   ├── intake_agent.py          # Gmail fetch/send/reply
│   ├── classifier_agent.py      # Email labeling
│   ├── drafter_agent.py         # Reply drafting
│   ├── calendar_agent.py        # Calendar actions
│   └── digest_agent.py          # Daily briefing synthesis
│
├── tools/
│   ├── gmail_tools.py           # Stateless Gmail API wrappers
│   └── calendar_tools.py        # Stateless Calendar API wrappers
│
├── models/
│   └── models.py                # All Pydantic models (PipelineState, RouterDecision, etc.)
│
├── llm_client.py                # Central Ollama client — swap model in one place
├── orchestrator.py              # Coordinates agents, owns pipeline state
├── main.py                      # Flask routes (thin layer)
│
└── frontend/
    └── chatbot.jsx              # React chat UI
```

---

## Setup

### 1. Python dependencies

```bash
pip install flask flask-cors pymongo pydantic \
  google-auth google-auth-oauthlib google-api-python-client \
  python-dotenv ollama
```

### 2. `.env` (backend)

```
CONNECTION_STRING=mongodb+srv://username:password@cluster.mongodb.net/
GOOGLE_CLIENT_ID=your-google-client-id
OLLAMA_API_KEY=your-ollama-cloud-key
```

### 3. `.env` (frontend, in React project root)

```
REACT_APP_GOOGLE_CLIENT_ID=your-google-client-id
```

### 4. Google credentials

- Download `credentials.json` from [Google Cloud Console](https://console.cloud.google.com)
- Enable **Gmail API** and **Google Calendar API**
- OAuth client type: **Desktop app**
- Add `http://localhost:8081` to authorized redirect URIs
- Required scopes:
  - `https://mail.google.com/`
  - `https://www.googleapis.com/auth/calendar`
  - `https://www.googleapis.com/auth/calendar.events`

### 5. First login

On first run, a browser tab opens for Google OAuth. After you authorize, the token saves to MongoDB automatically. You won't be prompted again unless you revoke access from [myaccount.google.com/permissions](https://myaccount.google.com/permissions).

If you're re-authing after a scope change (e.g. adding Calendar), delete your token document from MongoDB first and re-authorize.

### 6. `__init__.py` files

```bash
touch auth/__init__.py agents/__init__.py tools/__init__.py models/__init__.py
```

---

## Running

**Backend:**
```bash
cd backend
python main.py
# Flask runs on http://127.0.0.1:5000
```

**Frontend:**
```bash
cd frontend
npm install
npm start
# React runs on http://localhost:3000
```

---

## API

All requests go through a single `/chat` endpoint. The router handles everything else internally.

### `POST /chat`

```json
{
  "message": "check my emails",
  "user_email": "you@gmail.com",
  "user_name": "Your Name"
}
```

Response:
```json
{
  "response": "...",
  "steps": [
    { "agent": "RouterAgent", "action": "Intent: check_email (94% confident)", "status": "done" },
    { "agent": "IntakeAgent", "action": "Found 6 unread emails", "status": "done" },
    { "agent": "ClassifierAgent", "action": "Classifying 6 emails", "status": "done" },
    { "agent": "DigestAgent", "action": "Briefing ready", "status": "done" }
  ],
  "intent": "check_email"
}
```

The `steps` array is rendered as tool status chips in the frontend.

### `POST /login`
Verifies Google ID token, stores credentials in MongoDB.

### `POST /logout`
Revokes and deletes stored credentials for the user.

### `POST /pipeline/send-draft`
Approves and sends a pre-generated draft reply.

### `POST /pipeline/create-event`
Approves and creates a calendar event from a proposal.

---

## LLM

All agents use a central client in `llm_client.py`:

```python
from ollama import Client

client = Client(
    host="https://ollama.com",
    headers={"Authorization": "Bearer " + os.environ.get("OLLAMA_API_KEY")}
)
MODEL = "gpt-oss:120b"
```

To swap model or provider, change `MODEL` and `client` in `llm_client.py` — all agents pick it up automatically.

---

## `.gitignore`

```gitignore
# Backend secrets
.env
credentials.json
unified_token.json
__pycache__/
*.pyc
venv/

# Frontend
frontend/.env
frontend/.env.local
frontend/node_modules/
```

---

## What's Next

- **Session caching** — store `PipelineState` in Redis so `/pipeline/send-draft` doesn't re-run the pipeline to reconstruct context
- **Parallel classification** — use `asyncio.gather` to classify emails concurrently instead of sequentially
- **Gmail push notifications** — replace polling with Gmail Pub/Sub webhooks for real-time inbox updates
- **Draft approval UI** — review and edit drafts inline before sending, rather than auto-approving
- **Multi-user support** — the auth layer already supports it; just pass `user_email` consistently from the frontend session