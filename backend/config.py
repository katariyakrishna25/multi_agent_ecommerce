
import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

GROQ = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-120b"
)

PRODUCTS_API_URL = os.getenv("PRODUCTS_API_URL")

ORDERS_API_URL = os.getenv("ORDERS_API_URL")
