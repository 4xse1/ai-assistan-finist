from dotenv import load_dotenv
from openai import OpenAI
import os

load_dotenv()
key = os.getenv("OPENROUTER_API_KEY")
client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=key)
MODEL = 'nvidia/nemotron-3-ultra-550b-a55b:free'