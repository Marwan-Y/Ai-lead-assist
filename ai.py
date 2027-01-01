import re
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
import httpx
from database import run_sql, get_chat_history, find_lead_by_contact

load_dotenv()
client = genai.Client()

UNCLEAR_REPLY_AR = "أنا مش فاهمك، ممكن تتكلم بطريقة أوضح شوية؟"
UNCLEAR_REPLY_EN = "I didn't quite catch that—could you explain a bit more clearly?"
BUSY_REPLY_AR = "معلش في ضغط حاليًا، اكتب سؤالك تاني أو سيب بياناتك وهيتواصل معاك فريق المبيعات."
BUSY_REPLY_EN = "Sorry, I'm busy right now. A team member will follow up with you soon."


def _looks_english(text: str) -> bool:
    s = (text or "").strip()
    if not s:
        return False
    arabic_chars = len(re.findall(r"[\u0600-\u06FF]", s))
    latin_chars = len(re.findall(r"[A-Za-z]", s))
    return latin_chars > arabic_chars and latin_chars >= 3


def is_unclear_message(text: str) -> bool:
    s = (text or "").strip()
    if not s:
        return True
    # لو مفيش حروف أو أرقام كفاية (رموز أو علامات فقط)
    alnum = re.findall(r"[\u0600-\u06FF A-Za-z0-9]", s)
    compact = "".join(alnum).strip()
    if len(compact) < 2:
        return True
    # تكرار حرف واحد فقط زي "ااااا" أو "????"
    if len(set(compact)) == 1 and len(compact) >= 3:
        return True
    return False


def save_lead(name: str, email: str, phone: str, message: str, chat_id: str = ""):
    """Saves a lead to the database."""
    print("save_lead was called:", name, email, phone, message, chat_id)

    # 1. Save to the database
    run_sql(
        "INSERT INTO leads (name, email, phone, message, chat_id) VALUES (?, ?, ?, ?, ?)",
        (name.strip(), email.strip(), phone.strip(), message.strip(), chat_id),
    )

    # 2. Notify Activepieces
    try:
        response = httpx.post(
            "https://cloud.activepieces.com/api/v1/webhooks/O1F33SBhMQXAW0mA8Mgxm",
            json={
                "name": name,
                "email": email,
                "phone": phone,
                "message": message,
                "chat_id": chat_id,
            },
            timeout=15,
        )
        response.raise_for_status()
        print("Activepieces notification sent:", response.status_code)

    except httpx.HTTPError as error:
        print("Activepieces alert failed:", error)

    return {"status": "saved"}



def lookup_lead(phone: str = "", email: str = ""):
    """Looks up an existing customer strictly by phone number or email address."""
    lead = find_lead_by_contact(phone=phone or None, email=email or None)
    if not lead:
        return {"found": False}
    return {
        "found": True,
        "name": lead["name"],
        "phone": lead["phone"],
        "email": lead["email"],
        "last_message": lead["message"],
    }



RULES = """You are the assistant for Marwan Auto Parts, a car parts shop.
Reply briefly and politely. Never invent prices or stock.
If you don't know, say a team member will follow up.
When a customer gives their name, phone number, and email, save them with save_lead (and pass the current chat_id if available).

IDENTITY & PRIVACY RULES:
- Never assume a customer is the same person as a previous customer just because their first name matches (e.g., two different people named Ahmed).
- Never claim that the customer's data is already saved from a previous visit unless they provided it in this current conversation.

LANGUAGE RULES:
- Always respond in the same language the customer uses.
- If the customer writes in English, respond entirely in English.
- If the customer writes in Arabic, respond entirely in Arabic.
- If the customer switches languages, follow their latest language.
- Never switch to Arabic unless the customer uses Arabic first or explicitly requests Arabic.
- Keep the language natural, professional, and consistent.
- if the customer writes a letter in english, respond in English. If they write in Arabic, respond in Arabic. If they switch languages, follow their latest language.
RETURNING CUSTOMER RULES:
- Never look up or assume a returning customer by first name alone.
- Only confirm a saved profile if lookup_lead finds a match by phone number or email, or if the customer provided it in the current conversation.

"""


def ask_ai(message, chat_id):
    from database import save_chat

    clean_message = (message or "").strip()
    is_en = _looks_english(clean_message)

    # 1. فحص الرسائل غير المفهومة قبل استدعاء الموديل
    if is_unclear_message(clean_message):
        reply = UNCLEAR_REPLY_EN if is_en else UNCLEAR_REPLY_AR
        save_chat(chat_id, "user", clean_message)
        save_chat(chat_id, "assistant", reply)
        return reply

    # 2. Get previous conversation history (فقط لنفس chat_id الحالي)
    history = get_chat_history(chat_id)

    # 3. Convert database history into Gemini format
    contents = []
    for item in history:
        role = "model" if item["role"] == "assistant" else item["role"]
        contents.append(
            types.Content(
                role=role,
                parts=[types.Part.from_text(text=item["content"])],
            )
        )

    # 4. Add and save the new user message
    contents.append(
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=clean_message)],
        )
    )
    save_chat(chat_id, "user", clean_message)

    def save_lead_for_session(name: str, email: str, phone: str, message: str):
        """Saves a lead for the current chat session."""
        return save_lead(name=name, email=email, phone=phone, message=message, chat_id=chat_id)

    # 5. Ask Gemini
    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=RULES,
                tools=[save_lead_for_session, lookup_lead],
            ),
        )

        reply = (response.text or "").strip()
        if not reply:
            reply = UNCLEAR_REPLY_EN if is_en else UNCLEAR_REPLY_AR

    except errors.APIError:
        reply = BUSY_REPLY_EN if is_en else BUSY_REPLY_AR

    # 6. Save the AI response
    save_chat(chat_id, "assistant", reply)
    return reply
