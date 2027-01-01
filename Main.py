from pathlib import Path
import uuid
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from ai import ask_ai
from database import run_sql
import base64
import os
import secrets
from fastapi.responses import Response
from database import get_chat_history

# Testing persistent Neon database

# Resolve folders relative to this file, so the app works regardless of
# which directory the terminal is currently in.
BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="AI Leads Assistant")

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

@app.middleware("http")
async def protect_admin(request: Request, call_next):
    path = request.url.path
    # customers may use only the chat
    if path in ("/chat", "/chat-ui") or path.startswith("/static/"):
        return await call_next(request)

    password = os.getenv("ADMIN_PASSWORD")
    expected = "Basic " + base64.b64encode(f"admin:{password}".encode()).decode()
    given = request.headers.get("authorization", "")
    if password and secrets.compare_digest(given.encode(), expected.encode()):
        return await call_next(request)

    return Response("Login required", status_code=401,
                    headers={"WWW-Authenticate": "Basic"})

class Lead(BaseModel):
    name: str
    email: str
    phone: str
    message: str


class MessageUpdate(BaseModel):
    message: str


class ChatMessage(BaseModel):
    chat_id: str | None = None
    message: str


def find_lead(lead_id: int):
    """Return one lead as a dictionary, or None if it does not exist."""
    rows = run_sql("SELECT * FROM leads WHERE id = ?", (lead_id,))
    return rows[0] if rows else None


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    total_rows = run_sql("SELECT COUNT(*) AS total FROM leads")
    latest_rows = run_sql("SELECT * FROM leads ORDER BY id DESC LIMIT 1")
    recent_leads = run_sql("SELECT * FROM leads ORDER BY id DESC LIMIT 5")

    total_leads = total_rows[0]["total"] if total_rows else 0
    latest_lead = latest_rows[0] if latest_rows else None

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "active_page": "dashboard",
            "total_leads": total_leads,
            "latest_lead": latest_lead,
            "recent_leads": recent_leads,
        },
    )


@app.get("/about", response_class=HTMLResponse)
def about(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="about.html",
        context={"active_page": "about"},
    )


@app.get("/leads", response_class=HTMLResponse)
def list_leads(request: Request):
    leads = run_sql("SELECT * FROM leads ORDER BY id DESC")
    return templates.TemplateResponse(
        request=request,
        name="leads.html",
        context={
            "active_page": "leads",
            "leads": leads,
            "search_name": "",
        },
    )


# Keep this route above /leads/{lead_id}, so "search" is not treated as an ID.
@app.get("/leads/search", response_class=HTMLResponse)
def search_leads(request: Request, name: str = ""):
    leads = run_sql(
        "SELECT * FROM leads WHERE name ILIKE ? ORDER BY id DESC",
        (f"%{name.strip()}%",),
    )
    return templates.TemplateResponse(
        request=request,
        name="search_results.html",
        context={
            "active_page": "leads",
            "leads": leads,
            "search_name": name,
        },
    )


@app.get("/leads/{lead_id}", response_class=HTMLResponse)
def get_lead(lead_id: int, request: Request):
    lead = find_lead(lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")

    return templates.TemplateResponse(
        request=request,
        name="lead_details.html",
        context={"active_page": "leads", "lead": lead},
    )



@app.get("/chat-ui", response_class=HTMLResponse)
async def chat_ui(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="chat.html",
        context={}
    )




@app.post("/leads")
def add_lead(lead: Lead):
    run_sql(
        """
        INSERT INTO leads (name, email, phone, message)
        VALUES (?, ?, ?, ?)
        """,
        (lead.name, lead.email, lead.phone, lead.message),
    )
    return {"saved": lead.model_dump()}


@app.delete("/leads/{lead_id}")
def delete_lead(lead_id: int):
    lead = find_lead(lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")

    run_sql("DELETE FROM leads WHERE id = ?", (lead_id,))
    return {"deleted": lead_id}


@app.patch("/leads/{lead_id}")
def update_message(lead_id: int, update: MessageUpdate):
    lead = find_lead(lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")

    run_sql(
        "UPDATE leads SET message = ? WHERE id = ?",
        (update.message, lead_id),
    )
    return {"updated": find_lead(lead_id)}


@app.post("/chat/new")
def new_chat_session():
    return {"chat_id": str(uuid.uuid4())}



@app.post("/chat")
def chat(chat_message: ChatMessage):
    message = (chat_message.message or "").strip()
    if not message:
        raise HTTPException(status_code=400, detail="message is required")

    # لو الفرونت مبعتش chat_id، ولّد واحد جديد للجلسة الحالية فقط
    chat_id = (chat_message.chat_id or "").strip() or str(uuid.uuid4())
    reply = ask_ai(message, chat_id)
    return {"chat_id": chat_id, "reply": reply}

@app.get("/chat/history")
def chat_history(chat_id: str = Query(..., min_length=1)):
    messages = get_chat_history(chat_id, limit=30)
    return {"chat_id": chat_id, "messages": messages}