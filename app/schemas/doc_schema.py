from datetime import datetime
from pydantic import BaseModel
from app.models.document import DocumentStatus 

class DocumentResponse(BaseModel):
    id: int
    company_id: int
    display_name: str
    status: DocumentStatus 
    error_message: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True # 

class DocumentUploadResponse(BaseModel):
    id: int
    filename: str
    message: str = "Upload successful. Processing started."
    status: DocumentStatus = DocumentStatus.PENDING