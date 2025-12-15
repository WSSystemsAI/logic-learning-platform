from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..schemas.chat import ChatRequest, ChatResponse
from ..services.claude_service import ClaudeService
from ..routers.auth import get_current_user
from ..models import User

router = APIRouter()
claude_service = ClaudeService()


@router.post("/message", response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Send a message to the AI assistant and get a response.
    Context-aware for logic tutoring.
    """
    try:
        response = await claude_service.chat(
            message=request.message,
            conversation_history=request.conversation_history,
            context=request.context
        )
        return ChatResponse(
            message=response["message"],
            hints=response.get("hints", []),
            related_concepts=response.get("related_concepts", [])
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stream")
async def stream_message(
    request: ChatRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Stream a response from the AI assistant.
    """
    async def generate():
        async for chunk in claude_service.chat_stream(
            message=request.message,
            conversation_history=request.conversation_history,
            context=request.context
        ):
            yield f"data: {chunk}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@router.post("/explain-proof")
async def explain_proof(
    proof_text: str,
    logic_type: str = "TFL"
):
    """
    Get an AI explanation of a proof.
    """
    try:
        explanation = await claude_service.explain_proof(
            proof_text=proof_text,
            logic_type=logic_type
        )
        return {"explanation": explanation}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/hint")
async def get_hint(
    problem_description: str,
    current_progress: str = "",
    hint_level: int = 1
):
    """
    Get a progressive hint for a problem.
    hint_level: 1=subtle, 2=moderate, 3=direct
    """
    try:
        hint = await claude_service.get_hint(
            problem_description=problem_description,
            current_progress=current_progress,
            hint_level=hint_level
        )
        return {"hint": hint, "level": hint_level}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/explain-concept")
async def explain_concept(concept: str, level: str = "intermediate"):
    """
    Get an explanation of a logic concept.
    level: beginner, intermediate, advanced
    """
    try:
        explanation = await claude_service.explain_concept(
            concept=concept,
            level=level
        )
        return {"concept": concept, "explanation": explanation}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
