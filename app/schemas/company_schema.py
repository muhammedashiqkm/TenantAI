from pydantic import BaseModel
from typing import Optional

class CompanyBase(BaseModel):
    name: str
    company_id: str
    is_active: bool = True

class CompanyCreate(CompanyBase):
    pass

class CompanyUpdate(CompanyBase):
    pass

class CompanyRead(CompanyBase):
    id: int
    
    class Config:
        from_attributes = True