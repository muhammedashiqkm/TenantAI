import os
import shutil
import uuid
import re
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlmodel import Session, delete, update

from app.core.database import get_db
from app.core.config import settings
from app.core.security import get_current_user
from app.models.document import SourceDocument, DocumentStatus, DocumentChunk
from app.models.company import Company
from app.models.user import User
from app.tasks.doc_processor import process_document_task
from app.schemas.doc_schema import DocumentUploadResponse

router = APIRouter(tags=["Uploads"])

def clean_filename(name: str) -> str:
    """Remove special characters and spaces from company name for safety"""
    return re.sub(r'[^a-zA-Z0-9]', '_', name)

@router.post("/upload", response_model=DocumentUploadResponse)
def upload_document(
    file: UploadFile = File(...),
    company_id: int = Form(...),
    display_name: str = Form(...), 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    company = db.get(Company, company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Company not found.")


    safe_display_name = clean_filename(display_name)
    unique_id = str(uuid.uuid4())
    saved_filename = f"{safe_display_name}_{unique_id}.pdf"
    
    file_path = os.path.join(settings.UPLOAD_FOLDER, saved_filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    new_doc = SourceDocument(
        company_id=company_id,
        display_name=display_name,
        filename=saved_filename,
        status=DocumentStatus.PENDING
    )
    db.add(new_doc)
    db.commit()
    db.refresh(new_doc)

    try:
        process_document_task.delay(doc_id=new_doc.id)
    except Exception as e:
        new_doc.status = DocumentStatus.FAILED
        new_doc.error_message = "Processing queue unavailable."
        db.add(new_doc)
        db.commit()
        raise HTTPException(status_code=500, detail="Document saved, but processing failed to start.")

    return DocumentUploadResponse(
        id=new_doc.id,
        filename=saved_filename,
        status=DocumentStatus.PENDING
    )

@router.get("/documents/{doc_id}/view")
def view_document(
    doc_id: int, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Serves the PDF file inline so the browser displays it.
    Includes headers to prevent caching issues on updates.
    """
    doc = db.get(SourceDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    file_path = os.path.join(settings.UPLOAD_FOLDER, doc.filename)
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Physical file missing on server.")

    headers = {
        "Cache-Control": "no-cache, no-store, must-revalidate",
        "Pragma": "no-cache",
        "Expires": "0",
    }

    return FileResponse(
        file_path, 
        media_type="application/pdf", 
        filename=doc.display_name + ".pdf",
        content_disposition_type="inline",
        headers=headers
    )

@router.put("/documents/{doc_id}")
def update_document(
    doc_id: int,
    file: UploadFile = File(None),
    company_id: int = Form(...),
    display_name: str = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.get(SourceDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    old_company_id = doc.company_id
    
    doc.company_id = company_id
    doc.display_name = display_name

    if file:
        if not file.filename.endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Only PDF files are supported.")

        db.exec(delete(DocumentChunk).where(DocumentChunk.document_id == doc_id))
        
        old_path = os.path.join(settings.UPLOAD_FOLDER, doc.filename)
        if os.path.exists(old_path):
            try: os.remove(old_path)
            except OSError: pass 
            
        safe_display_name = clean_filename(display_name)
        unique_id = str(uuid.uuid4())
        saved_filename = f"{safe_display_name}_{unique_id}.pdf"
        
        file_path = os.path.join(settings.UPLOAD_FOLDER, saved_filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        doc.filename = saved_filename
        doc.status = DocumentStatus.PENDING
        doc.error_message = None
        
        db.add(doc)
        db.commit() 
        db.refresh(doc)
        
        try:
            process_document_task.delay(doc_id=doc.id)
        except Exception:
             doc.status = DocumentStatus.FAILED
             doc.error_message = "Processing queue unavailable."
             db.add(doc)
             db.commit()
             raise HTTPException(status_code=500, detail="File updated, but processing failed.")
    
    else:
        if old_company_id != company_id:
            db.exec(
                update(DocumentChunk)
                .where(DocumentChunk.document_id == doc_id)
                .values(company_id=company_id)
            )

        db.add(doc)
        db.commit()
        db.refresh(doc)

    return {"ok": True, "message": "Document updated", "id": doc.id}

@router.delete("/documents/{doc_id}")
def delete_document(
    doc_id: int, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.get(SourceDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    try:
        db.exec(delete(DocumentChunk).where(DocumentChunk.document_id == doc_id))
        file_path = os.path.join(settings.UPLOAD_FOLDER, doc.filename)
        if os.path.exists(file_path):
            os.remove(file_path)
    except Exception as e:
        print(f"Warning during delete: {e}")

    db.delete(doc)
    db.commit()
    
    return {"ok": True, "message": "Document and all chunks deleted successfully"}