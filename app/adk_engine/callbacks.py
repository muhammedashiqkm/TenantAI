import logging
from sqlmodel import Session
from app.core.database import engine
from app.models.logs import TokenUsageLog

logger = logging.getLogger("app")

def log_token_usage(event, context_data: dict = None):
    """
    Extracts usage stats from ADK events and saves to Postgres.
    Designed to run inside a BackgroundTask to avoid blocking the chat response.
    """
    
    usage_data = None
    if hasattr(event, "usage_metadata") and event.usage_metadata:
        usage_data = event.usage_metadata
    elif hasattr(event, "usage") and event.usage:
        usage_data = event.usage

    if not usage_data:
        return

    data = context_data or {}
    
    if not data and hasattr(event, "state"):
        data = getattr(event, "state", {}) or {}


    raw_company_id = data.get("company_id")
    try:
        company_id = int(raw_company_id) if raw_company_id else None
    except (ValueError, TypeError):
        logger.warning(f"Token Log Skipped: Invalid company_id format '{raw_company_id}'")
        return

    if not company_id:
        logger.warning("Token Usage Log Skipped: No company_id provided.")
        return

    session_id = str(data.get("session_id", "unknown"))
    model_id = str(data.get("model_id", "unknown"))

    try:
        input_tokens = 0
        output_tokens = 0

        if hasattr(usage_data, "prompt_token_count"):
            input_tokens = usage_data.prompt_token_count
            output_tokens = getattr(usage_data, "candidates_token_count", 0)
        
        elif hasattr(usage_data, "prompt_tokens"):
            input_tokens = usage_data.prompt_tokens
            output_tokens = getattr(usage_data, "completion_tokens", 0)

        if input_tokens > 0 or output_tokens > 0:
            with Session(engine) as db_session:
                log_entry = TokenUsageLog(
                    company_id=company_id,
                    session_id=session_id,
                    model_id=model_id,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens
                )
                db_session.add(log_entry)
                db_session.commit()
                logger.debug(f"Logged tokens: {input_tokens}/{output_tokens} (Company: {company_id})")
            
    except Exception as e:
        logger.error(f"Failed to log token usage: {str(e)}")