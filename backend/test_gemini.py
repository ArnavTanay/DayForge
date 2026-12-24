import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(Path(__file__).parent / ".env", override=True)
client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"],
    http_options=types.HttpOptions(
        timeout=60_000,
        retry_options=types.HttpRetryOptions(attempts=1),
    ),
)
print("Calling", os.environ["GEMINI_MODEL"], flush=True)
reply = client.models.generate_content(
    model=os.environ["GEMINI_MODEL"],
    contents="Reply with only: DayForge AI ready",
)
print(reply.text)