from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from database import run_sql
import os
import httpx



load_dotenv()
client = genai.Client()

def save_lead(name: str, email: str, phone: str, message: str):
    """Saves a lead to the database."""
    print("save_lead was called:", name, email, phone, message)

    # 1. save to the database
    run_sql(
        "INSERT INTO leads (name, email, phone, message) VALUES (?, ?, ?, ?)",
        (name, email, phone, message),
    )

    # 2. then tell n8n
    try:
        httpx.post(
            os.environ["N8N_WEBHOOK_URL"],
            json={"name": name, "email": email, "phone": phone, "message": message},
            timeout=10,
        ).raise_for_status()
    except (httpx.HTTPError, KeyError) as error:
        print("n8n alert failed:", error)

    return {"status": "saved"}


RULES = """You are the assistant for Marwan Auto Parts, a car parts shop.
Reply briefly and politely. Never invent prices or stock.
If you don't know, say a team member will follow up, When a customer gives their name and phone number and email, save them with save_lead.."""

def ask_ai(message):
    try:
        response = client.models.generate_content(
            model = "gemini-3.5-flash-lite",
            contents = message,
            config = types.GenerateContentConfig(system_instruction=RULES, tools = [save_lead]),
        )
        return response.text
    except errors.APIError:
        return "Sorry, I'm busy right now, A team member will follow up with you soon."


if __name__ == "__main__":
    print(ask_ai("Hey"))
