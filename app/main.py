from fastapi import FastAPI

from app.database import init_db
from app.routers import expenses, agent, rag

app = FastAPI(
    title="Smart Finance AI Agent",
    description="Personal finance AI agent built with FastAPI, SQLite, and Gemini.",
    version="0.2.0",
)

init_db()

app.include_router(expenses.router)
app.include_router(agent.router)
app.include_router(rag.router)