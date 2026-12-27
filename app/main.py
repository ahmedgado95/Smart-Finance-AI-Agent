from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Smart Finance AI Agent")

class HealthResponse(BaseModel):
    status: str
    phase: str

@app.get("/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(status="running", phase="Phase 1 - Foundations")