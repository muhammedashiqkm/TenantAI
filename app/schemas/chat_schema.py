from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="The user's question")
    model_id: str = Field(default="gemini-2.5-flash", description="gemini-2.5-flash, gpt-4, etc.")
    company_id: str = Field(..., description="The unique string ID of the company")
    session_id: str = Field(..., description="Unique session identifier")

class ChatResponse(BaseModel):
    response: str
    company_id: str
    session_id: str  
    
class ClearSessionRequest(BaseModel):
    company_id: str = Field(..., description="The unique string ID of the company")
    session_id: str = Field(..., description="Unique session identifier to clear")