from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.schemas import AskRequest, AskResponse
from app.services.agent_service import run_agent, stream_agent
from app.services.graph_agent import run_graph_agent

router = APIRouter(tags=["AI Agent"])


@router.post("/ask", response_model=AskResponse)
def ask_agent(request: AskRequest):
    try:
        answer = run_agent(request.question, request.session_id)
        return AskResponse(answer=answer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ask/stream")
async def ask_agent_stream(request: AskRequest):
    return StreamingResponse(
        stream_agent(request.question, request.session_id),
        media_type="text/event-stream",
    )

@router.post("/ask/graph")
def ask_agent_graph(payload: AskRequest):
    return run_graph_agent(question=payload.question, session_id=payload.session_id)