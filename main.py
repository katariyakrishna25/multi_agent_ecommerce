from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=True)

from backend.routes import router
from backend.auth_routes import router as auth_router
from backend.admin_routes import router as admin_router

app = FastAPI(
    title="multi-agent e-commerce AI Assistant",
    description="AI-powered e-commerce multi-agent system",
    version="1.0.0",
)

app.include_router(router)
app.include_router(admin_router)
app.include_router(auth_router)


@app.get("/")
def home():
    return {
        "project": "multi-agent e-commerce AI assistant",
        "status": "running",
        "version": "1.0.0",
    }