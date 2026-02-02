from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field

class Company(SQLModel, table=True):
    __tablename__ = "companies"

    id: Optional[int] = Field(default=None, primary_key=True)
    company_id: str = Field(unique=True, index=True, max_length=100)
    name: str = Field(index=True, max_length=100)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = Field(default=True)