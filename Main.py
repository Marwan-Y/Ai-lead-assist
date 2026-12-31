from fastapi import FastAPI
from pydantic import BaseModel
from fastapi import FastAPI, HTTPException
from ai import ask_ai
from database import run_sql
from fastapi.responses import HTMLResponse






app = FastAPI()


@app.get("/about", response_class=HTMLResponse)
def about():
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>About | AI Customer Assistant</title>

        <style>
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }

            body {
                font-family: Arial, sans-serif;
                background: #0f172a;
                color: #f8fafc;
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;
                padding: 20px;
            }

            .container {
                max-width: 650px;
                text-align: center;
                background: #1e293b;
                padding: 55px 40px;
                border-radius: 20px;
                border: 1px solid #334155;
                box-shadow: 0 20px 50px rgba(0,0,0,0.3);
            }

            .icon {
                font-size: 55px;
                margin-bottom: 25px;
            }

            h1 {
                font-size: 36px;
                margin-bottom: 20px;
                color: #38bdf8;
            }

            p {
                font-size: 17px;
                line-height: 1.8;
                color: #cbd5e1;
                margin-bottom: 30px;
            }

            .features {
                display: flex;
                justify-content: center;
                gap: 12px;
                flex-wrap: wrap;
            }

            .feature {
                background: #334155;
                padding: 12px 18px;
                border-radius: 10px;
                font-size: 14px;
                color: #7dd3fc;
            }

            footer {
                margin-top: 40px;
                font-size: 12px;
                color: #64748b;
            }
        </style>
    </head>

    <body>
        <div class="container">

            <div class="icon">🤖</div>

            <h1>About Our AI Assistant</h1>

            <p>
                An intelligent AI-powered assistant designed to answer
                customer inquiries, provide helpful information, and
                automatically capture potential leads.
            </p>

            <div class="features">
                <div class="feature">AI Customer Support</div>
                <div class="feature">Smart Lead Generation</div>
                <div class="feature">24/7 Availability</div>
            </div>

            <footer>
                Powered by Artificial Intelligence
            </footer>

        </div>
    </body>
    </html>
    """

@app.get("/")
def home():
    return {"message": "Lead assistant is running"}



class Lead(BaseModel):
    name: str
    email: str
    phone: str
    message: str

class MessageUpdate(BaseModel):
    message: str

@app.post("/leads")
def add_lead(lead: Lead):
    run_sql("""
        INSERT INTO leads (name, email, phone, message)
        VALUES (?, ?, ?, ?)
    """, (lead.name, lead.email, lead.phone, lead.message))
    return {"saved": lead}

@app.get("/leads", response_class=HTMLResponse)
def list_leads():
    leads = run_sql("SELECT ROW_NUMBER() OVER (ORDER BY id) AS number, * FROM leads")
    
    rows = ""
    for lead in leads:
        rows += f"""
        <tr>
            <td>{lead.get('number')}</td>
            <td>{lead.get('id')}</td>
            <td>{lead.get('name')}</td>
            <td>{lead.get('email')}</td>
            <td>{lead.get('phone')}</td>
            <td>{lead.get('message')}</td>
        </tr>
        """
    
    html = f"""
    <html>
    <head>
        <title>Leads</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            table {{ border-collapse: collapse; width: 100%; }}
            th, td {{ border: 1px solid #ccc; padding: 8px 12px; text-align: left; }}
            th {{ background: #eee; }}
            tr:nth-child(even) {{ background: #f9f9f9; }}
        </style>
    </head>
    <body>
        <h1>Leads</h1>
        <table>
            <thead>
                <tr>
                    <th>Number</th>
                    <th>ID</th>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Phone</th>
                    <th>Message</th>
                </tr>
            </thead>
            <tbody>
                {rows}
            </tbody>
        </table>
    </body>
    </html>
    """
    return html








run_sql("""
CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT NOT NULL,
    message TEXT NOT NULL
)
""")
@app.get("/leads/search", response_class=HTMLResponse)
def search_leads(name: str):
    leads = run_sql("SELECT * FROM leads WHERE name LIKE ?", (f"%{name}%",))
    
    if not leads:
        return f"""
        <html>
        <head>
            <title>Search Results</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
            </style>
        </head>
        <body>
            <h1>Search Results for "{name}"</h1>
            <p>No leads found.</p>
            <a href="/leads">← Back to all leads</a>
        </body>
        </html>
        """
    
    rows = ""
    for lead in leads:
        rows += f"""
        <tr>
            <td>{lead.get('id', '')}</td>
            <td>{lead.get('name', '')}</td>
            <td>{lead.get('email', '')}</td>
            <td>{lead.get('phone', '')}</td>
            <td>{lead.get('message', '')}</td>
        </tr>
        """
    
    html = f"""
    <html>
    <head>
        <title>Search Results</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            table {{ border-collapse: collapse; width: 100%; margin-top: 15px; }}
            th, td {{ border: 1px solid #ccc; padding: 8px 12px; text-align: left; }}
            th {{ background: #eee; }}
            tr:nth-child(even) {{ background: #f9f9f9; }}
            a {{ text-decoration: none; color: #0066cc; }}
        </style>
    </head>
    <body>
        <h1>Search Results for "{name}"</h1>
        <p>Found {len(leads)} lead(s)</p>
        <table>
            <thead>
                <tr>
                    <th>ID</th>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Phone</th>
                    <th>Message</th>
                </tr>
            </thead>
            <tbody>
                {rows}
            </tbody>
        </table>
        <br>
        <a href="/leads">← Back to all leads</a>
    </body>
    </html>
    """
    return html


@app.get("/leads/{lead_id}", response_class=HTMLResponse)
def get_lead(lead_id: int):
    rows = run_sql("SELECT * FROM leads WHERE id = ?", (lead_id,))
    
    if not rows:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    lead = rows[0]
    
    html = f"""
    <html>
    <head>
        <title>Lead #{lead.get('id')}</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 20px;
                max-width: 600px;
            }}
            .card {{
                border: 1px solid #ccc;
                border-radius: 10px;
                padding: 20px;
                background: #f9f9f9;
            }}
            .row {{
                margin-bottom: 12px;
            }}
            .label {{
                font-weight: bold;
                display: inline-block;
                width: 90px;
                color: #555;
            }}
            a {{
                text-decoration: none;
                color: #0066cc;
            }}
        </style>
    </head>
    <body>
        <h1>Lead Details</h1>
        
        <div class="card">
            <div class="row"><span class="label">ID:</span> {lead.get('id')}</div>
            <div class="row"><span class="label">Name:</span> {lead.get('name')}</div>
            <div class="row"><span class="label">Email:</span> {lead.get('email')}</div>
            <div class="row"><span class="label">Phone:</span> {lead.get('phone')}</div>
            <div class="row"><span class="label">Message:</span> {lead.get('message')}</div>
        </div>
        
        <br>
        <a href="/leads">← Back to all leads</a>
    </body>
    </html>
    """
    return html
     
   


@app.delete("/leads/{lead_id}") # trigger
def delete_lead(lead_id: int):  # what i need for it to work
    get_lead(lead_id) # check the leads exist
    run_sql("DELETE FROM leads where id = ?", (lead_id,))  # delete it from db
    return {"deleted": lead_id}   # say what was deleted



@app.patch("/leads/{lead_id}")
def update_message(lead_id: int, update: MessageUpdate):
  get_lead(lead_id)   # check if the lead exists
  run_sql("UPDATE leads SET message = ? WHERE id = ?", (update.message, lead_id))     # change its message in databaase
  return get_lead(lead_id)   # return the updated lead


class ChatMessage(BaseModel):
    chat_id: str
    message: str


@app.post("/chat")
def chat(chat_message: ChatMessage):
    reply = ask_ai(
        chat_message.message,
        chat_message.chat_id
    )
    return {"reply": reply}


    
     
 

