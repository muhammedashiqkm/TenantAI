import logging
from app.core.config import settings
from google.adk.models.lite_llm import LiteLlm

logger = logging.getLogger("app")

def get_llm_config(model_id: str) -> LiteLlm:
    """
    Factory function to create a LiteLLM configuration.
    Maps frontend model IDs to LiteLLM provider formats.
    """
    
    provider_model = "gemini/gemini-2.5-flash"
    api_key = settings.GOOGLE_API_KEY
    
    clean_model_id = model_id.lower().strip()

    try:
        if "gemini" in clean_model_id:
            if not settings.GOOGLE_API_KEY:
                raise ValueError("Google API Key missing for Gemini model.")
            provider_model = f"gemini/{model_id}" 
            api_key = settings.GOOGLE_API_KEY
            
        elif "gpt" in clean_model_id:
            if not settings.OPENAI_API_KEY:
                raise ValueError("OpenAI API Key missing in settings.")
            provider_model = f"openai/{model_id}"
            api_key = settings.OPENAI_API_KEY
            
        elif "deepseek" in clean_model_id:
            provider_model = f"ollama/{model_id}"
            api_key = settings.DEEPSEEK_API_KEY or "ollama" 
            
        # Add more providers here (Claude, etc.)

        return LiteLlm(
            model=provider_model,
            api_key=api_key
        )

    except Exception as e:
        logger.error(f"LLM Configuration Error for {model_id}: {e}")
        logger.warning("Falling back to Gemini 2.5 Flash default.")
        return LiteLlm(
            model="gemini/gemini-2.5-flash",
            api_key=settings.GOOGLE_API_KEY
        )