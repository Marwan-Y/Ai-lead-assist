from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv()
client = genai.Client()

RULES = """You are the assistant for Marwan Auto Parts, a car parts shop.
Reply briefly and politely. Never invent prices or stock.
If you don't know, say a team member will follow up."""

def ask_ai(message):
    try:
        response = client.models.generate_content(
            model = "gemini-3.5-flash-lite",
            contents = message,
            config = types.GenerateContentConfig(system_instruction=RULES),
        )
        return response.text
    except errors.ApiError:
        return "Sorry, I'm busy right now, A team member will follow up with you soon."


if __name__ == "__main__":
    print(ask_ai("Hey"))
