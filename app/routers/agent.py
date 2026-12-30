from fastapi import APIRouter, HTTPException

from app.schemas import AskRequest, AskResponse
from app.services.agent_service import run_agent

router = APIRouter(tags=["AI Agent"])


@router.post("/ask", response_model=AskResponse)
def ask_agent(request: AskRequest):
    try:
        answer = run_agent(request.question, request.session_id)
        return AskResponse(answer=answer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))