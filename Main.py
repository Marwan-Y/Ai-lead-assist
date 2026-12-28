from fastapi import FastAPI
from pydantic import BaseModel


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

leads = []

@app.post("/leads")
def add_lead(lead: Lead):
    leads.append(lead)
    return {"saved": lead, "total": len(leads)}

@app.get("/leads")
def list_leads():
    return leads

