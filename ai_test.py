from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client()

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents = "Greet a new customer of a car parts shop in one sentence.",

)
print(response.text)

