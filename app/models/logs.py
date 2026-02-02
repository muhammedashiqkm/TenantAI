from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field

class TokenUsageLog(SQLModel, table=True):
    __tablename__ = "token_usage_logs"

    id: Optional[int] = Field(default=None, primary_key=True)
    company_id: int = Field(foreign_key="companies.id", index=True)
    model_id: str = Field(max_length=50)
    session_id: str = Field(index=True, max_length=100)
    input_tokens: int = Field(default=0)
    output_tokens: int = Field(default=0)
    timestamp: datetime = Field(default_factory=datetime.utcnow, index=True)