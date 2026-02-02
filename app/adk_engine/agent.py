from google.adk.agents import Agent
from app.adk_engine.tools import retrieve_knowledge_tool 
from app.adk_engine.llm_router import get_llm_config
from app.adk_engine.instructions import get_agent_instruction

def get_agent(model_id: str, company_name: str) -> Agent:
    """
    Creates an ephemeral Agent instance configured for the specific request.
    
    Args:
        model_id: The ID of the model to use (e.g., 'gemini-2.5-flash').
        company_name: Used to personalize the system instruction.
    """
    
    llm_config = get_llm_config(model_id)
  
    instruction = get_agent_instruction(company_name)
    
    return Agent(
        name="enterprise_rag_agent",
        model=llm_config,
        tools=[retrieve_knowledge_tool],
        instruction=instruction
    )