AI Leads Assistant (Marwan Auto Parts)

A FastAPI-based conversational AI assistant designed to welcome visitors, answer in Arabic or English, capture customer leads, isolate chat sessions, and notify the sales team.

Live Demo: https://lead-assistant.marwanyasser18.workers.dev/chat-ui

Key Features
- Bilingual Support: Responds in Arabic or English to match the customer's language, with Arabic fallback messages for unclear inputs or busy states

- Session Isolation & Persistence: Tracks conversations by chat_id in localStorage (marwan_chat_id), restores prior messages on reload, and avoids identity collisions between customers who share a first name

- Verified Returning-Customer Lookup: Supports matching returning leads strictly by phone number or email rather than name alone

- Lead Capture & Alerts: Persists captured leads (name, email, phone, message, and chat_id) and triggers outbound webhook notifications (Activepieces / team alert workflows)

- Admin Dashboard & Management: Includes Basic Auth-protected routes for viewing, searching, updating, and deleting leads alongside /chat and /chat-ui
Architecture

- Backend: FastAPI with Jinja2 templates and static asset serving
LLM & Tool Calling: Google GenAI SDK (google-genai) using gemini-3.5-flash-lite with lead-capture/lookup tools

- Database: Neon PostgreSQL (psycopg with dict_row) for leads and conversation_history

- Edge Routing: Hosted on Render and fronted by a Cloudflare Worker proxy to keep access reliable from Egypt
