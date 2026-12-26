
from langchain_groq import ChatGroq
from backend.config import GROQ_API_KEY, GROQ


def GET_LLM():

    if not GROQ_API_KEY:
        raise ValueError(
            "GROQ_API_KEY missing. Check your .env file."
        )

    if not GROQ:
        raise ValueError(
            "GROQ model name missing. Check backend/config.py"
        )

    llm = ChatGroq(
        model=GROQ,
        temperature=0.3,
        api_key=GROQ_API_KEY
    )

    return llm
