import os
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select, delete

from app.core.database import get_db
from app.core.config import settings
from app.core.security import get_current_user
from app.models.company import Company
from app.models.user import User
from app.models.document import SourceDocument, DocumentChunk
from app.models.logs import TokenUsageLog
from app.schemas.company_schema import CompanyCreate, CompanyUpdate, CompanyRead

router = APIRouter(prefix="/companies", tags=["Companies API"])

@router.post("/", response_model=CompanyRead)
def create_company(
    company_data: CompanyCreate, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    existing = db.exec(select(Company).where(Company.company_id == company_data.company_id)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Company ID already exists.")

    new_company = Company.from_orm(company_data)
    db.add(new_company)
    db.commit()
    db.refresh(new_company)
    return new_company

@router.put("/{company_id}", response_model=CompanyRead)
def update_company(
    company_id: int, 
    company_data: CompanyUpdate, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    company = db.get(Company, company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Company not found.")

    company.name = company_data.name
    company.company_id = company_data.company_id
    company.is_active = company_data.is_active
    
    db.add(company)
    db.commit()
    db.refresh(company)
    return company

@router.delete("/{company_id}")
def delete_company(
    company_id: int, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Performs a hard delete of the company and all associated data:
    1. Usage Logs
    2. Vector Chunks
    3. Physical PDF Files
    4. Document Metadata
    5. The Company itself
    """
    company = db.get(Company, company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Company not found.")
    
    try:
        statement = select(SourceDocument).where(SourceDocument.company_id == company_id)
        documents = db.exec(statement).all()
        doc_ids = [doc.id for doc in documents]

        for doc in documents:
            try:
                file_path = os.path.join(settings.UPLOAD_FOLDER, doc.filename)
                if os.path.exists(file_path):
                    os.remove(file_path)
            except Exception as e:
                print(f"Warning: Could not delete file {doc.filename}: {e}")

        if doc_ids:
            db.exec(delete(DocumentChunk).where(DocumentChunk.document_id.in_(doc_ids)))

        db.exec(delete(TokenUsageLog).where(TokenUsageLog.company_id == company_id))

        db.exec(delete(SourceDocument).where(SourceDocument.company_id == company_id))

        db.delete(company)
        
        db.commit()
        return {"ok": True, "message": "Company and all associated data deleted successfully"}

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Delete failed: {str(e)}")