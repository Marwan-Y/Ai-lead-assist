from fastapi import FastAPI
from pydantic import BaseModel
import sqlite3
from fastapi import FastAPI, HTTPException
from ai import ask_ai




app = FastAPI()

@app.get("/")
def home():
    return {"message": "Lead assistant is running"}

@app.get("/hello/{name}")
def hello(name: str):
    return {"message": f"hello {name}, عامله ايه ."}


@app.get("/about")
def about():
    return {"message": "An AI assistant that answers customers and saves leads."}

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

@app.get("/leads")
def list_leads():
    return run_sql("SELECT * FROM leads")

def run_sql(sql, values=()):
    db = sqlite3.connect("leads.db")
    db.row_factory = sqlite3.Row
    rows = db.execute(sql, values).fetchall()
    db.commit()
    db.close()
    return [dict(row) for row in rows]

run_sql("""
CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT NOT NULL,
    message TEXT NOT NULL
)
""")
@app.get("/leads/search")
def search_leads(name: str):
    return run_sql("SELECT * FROM leads WHERE name LIKE ?", (f"%{name}%",))


@app.get("/leads/{lead_id}")
def get_lead(lead_id: int):
    rows = run_sql("SELECT * FROM leads where id = ?", (lead_id,))
    if not rows:
        raise HTTPException(status_code=404, detail="lead not found")
    return rows[0]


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
    message: str


@app.post("/chat")
def chat(chat_message: ChatMessage):
    reply = ask_ai(chat_message.message)
    return {"reply": reply}


    
     
 

