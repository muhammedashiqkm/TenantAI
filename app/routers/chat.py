import logging
import traceback
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from sqlmodel import Session, select


from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService
from google.genai import types 


from app.core.database import get_db
from app.core.config import settings
from app.core.security import get_current_user
from app.models.company import Company
from app.models.user import User
from app.schemas.chat_schema import ChatRequest, ChatResponse, ClearSessionRequest
from app.adk_engine.agent import get_agent
from app.adk_engine.callbacks import log_token_usage

router = APIRouter(tags=["Chat"])
logger = logging.getLogger("app")

APP_NAME = settings.PROJECT_NAME

def get_session_service():
    """Helper to initialize the ADK Session Service with Async Driver"""
    raw_url = str(settings.SQLALCHEMY_DATABASE_URI)
    if "postgresql://" in raw_url and "asyncpg" not in raw_url:
        async_db_url = raw_url.replace("postgresql://", "postgresql+asyncpg://")
    else:
        async_db_url = raw_url
    return DatabaseSessionService(db_url=async_db_url)


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(
    request: ChatRequest, 
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Main Chat Endpoint (Production Ready)
    - Authentication Enabled
    - Non-blocking Token Logging
    - Robust Error Handling
    """
    
    statement = select(Company).where(Company.company_id == request.company_id)
    company = db.exec(statement).first()

    if not company:
        raise HTTPException(status_code=404, detail="Company ID not found.")
    if not company.is_active:
        raise HTTPException(status_code=403, detail="Company account is inactive.")


    agent = get_agent(model_id=request.model_id, company_name=company.name)
    session_service = get_session_service()
    USER_ID = request.company_id 
    
    current_session = await session_service.get_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=request.session_id
    )
    
    if not current_session:
        await session_service.create_session(
            app_name=APP_NAME,
            user_id=USER_ID,
            session_id=request.session_id
        )
    
    
    runner = Runner(
        agent=agent, 
        session_service=session_service,
        app_name=APP_NAME
    )
    
    try:
        user_msg = types.Content(
            role='user', 
            parts=[types.Part(text=request.message)]
        )

        final_text = "No response generated."
        
        
        async for event in runner.run_async(
            new_message=user_msg, 
            session_id=request.session_id,
            user_id=USER_ID
        ):
           
            if hasattr(event, "usage_metadata") or hasattr(event, "usage"):
                log_context = {
                    "company_id": company.id,
                    "model_id": request.model_id,
                    "session_id": request.session_id
                }
                
                background_tasks.add_task(log_token_usage, event, log_context)

            if hasattr(event, 'is_final_response') and event.is_final_response():
                if event.content and event.content.parts:
                    final_text = event.content.parts[0].text
            elif hasattr(event, 'text'):
                final_text = event.text

        return ChatResponse(
            response=final_text,
            company_id=request.company_id,
            session_id=request.session_id
        )

    except Exception as e:
        logger.error(f"Chat Error: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Internal AI Error: {str(e)}")


@router.post("/clear-session")
async def clear_session(
    request: ClearSessionRequest, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Clears the conversation history for a specific session ID.
    Verifies that the session actually exists for the given Company ID before deleting.
    """
    statement = select(Company).where(Company.company_id == request.company_id)
    company = db.exec(statement).first()

    if not company:
        raise HTTPException(status_code=404, detail="Company ID not found.")

    session_service = get_session_service()
    USER_ID = request.company_id

    try:
        existing_session = await session_service.get_session(
            app_name=APP_NAME,
            user_id=USER_ID,
            session_id=request.session_id
        )

        if not existing_session:
            raise HTTPException(
                status_code=404, 
                detail=f"Session '{request.session_id}' not found for company '{request.company_id}'."
            )

        await session_service.delete_session(
            app_name=APP_NAME,
            user_id=USER_ID,
            session_id=request.session_id
        )
        return {"message": "Session history cleared successfully", "session_id": request.session_id}

    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Clear Session Error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to clear session history.")