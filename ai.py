from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
import os
import httpx
from database import run_sql, get_chat_history



load_dotenv()
client = genai.Client()



def save_lead(name: str, email: str, phone: str, message: str):
    """Saves a lead to the database."""
    print("save_lead was called:", name, email, phone, message)

    # 1. Save to the database
    run_sql(
        "INSERT INTO leads (name, email, phone, message) VALUES (?, ?, ?, ?)",
        (name, email, phone, message),
    )

    # 2. Notify Activepieces
    try:
        response = httpx.post(
            "https://cloud.activepieces.com/api/v1/webhooks/O1F33SBhMQXAW0mA8Mgxm",
            json={
                "name": name,
                "email": email,
                "phone": phone,
                "message": message
            },
            timeout=15,
        )
        response.raise_for_status()
        print("Activepieces notification sent:", response.status_code)

    except httpx.HTTPError as error:
        print("Activepieces alert failed:", error)

    return {"status": "saved"}



RULES = """You are the assistant for Marwan Auto Parts, a car parts shop.
Reply briefly and politely. Never invent prices or stock.
If you don't know, say a team member will follow up, When a customer gives their name and phone number and email, save them with save_lead..
LANGUAGE RULES:
- Always respond in the same language the customer uses.
- If the customer writes in English, respond entirely in English.
- If the customer writes in Arabic, respond entirely in Arabic.
- If the customer switches languages, follow their latest language.
- Never switch to Arabic unless the customer uses Arabic first or explicitly requests Arabic.
- Keep the language natural, professional, and consistent.


"""

def ask_ai(message, chat_id):
    from database import save_chat

    # 1. Get previous conversation history
    history = get_chat_history(chat_id)

    # 2. Convert database history into Gemini format
    contents = []

    for item in history:
        role = item["role"]

        # Gemini uses "model", not "assistant"
        if role == "assistant":
            role = "model"

        contents.append(
            types.Content(
                role=role,
                parts=[
                    types.Part.from_text(text=item["content"])
                ]
            )
        )

    # 3. Add and save the new user message
    contents.append(
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(text=message)
            ]
        )
    )

    save_chat(chat_id, "user", message)

    # 4. Ask Gemini
    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=RULES,
                tools=[save_lead]
            ),
        )

        reply = response.text or "Sorry, I couldn't generate a response."

    except errors.APIError:
        reply = "Sorry, I'm busy right now. A team member will follow up with you soon."

    # 5. Save the AI response
    save_chat(chat_id, "assistant", reply)

    return reply

