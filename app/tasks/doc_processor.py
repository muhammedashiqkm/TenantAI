import os
import logging
from sqlmodel import Session, select
from app.core.database import engine
from app.core.config import settings
from app.tasks.celery_app import celery_app
from app.models.document import SourceDocument, DocumentStatus, DocumentChunk
from pypdf import PdfReader
# ✅ Import 'types' to configure dimensionality
from google.genai import Client, types 

logger = logging.getLogger("app")

# Initialize GenAI Client
client = Client(api_key=settings.GOOGLE_API_KEY)

@celery_app.task(name="app.tasks.doc_processor.process_document_task")
def process_document_task(doc_id: int):
    logger.info(f"Starting processing for Document ID: {doc_id}")
    
    with Session(engine) as session:
        doc = session.get(SourceDocument, doc_id)
        if not doc:
            logger.error(f"Document {doc_id} not found.")
            return

        try:
            doc.status = DocumentStatus.PROCESSING
            session.add(doc)
            session.commit()
            session.refresh(doc)

            file_path = os.path.join(settings.UPLOAD_FOLDER, doc.filename)
            
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"File not found on disk: {file_path}")

            reader = PdfReader(file_path)
            full_text = ""
            for page in reader.pages:
                full_text += page.extract_text() + "\n"

            if not full_text.strip():
                raise ValueError("PDF is empty or could not be read.")

            chunk_size = 1000
            text_chunks = [full_text[i:i+chunk_size] for i in range(0, len(full_text), chunk_size)]

            for chunk_text in text_chunks:
                
                response = client.models.embed_content(
                    model=settings.GOOGLE_EMBEDING_MODEL,
                    contents=chunk_text,
                    config=types.EmbedContentConfig(
                        output_dimensionality=768
                    )
                )
                
                embedding_vector = response.embeddings[0].values

                db_chunk = DocumentChunk(
                    document_id=doc.id,
                    company_id=doc.company_id,
                    content=chunk_text,
                    embedding=embedding_vector
                )
                session.add(db_chunk)

            doc.status = DocumentStatus.COMPLETED
            session.add(doc)
            session.commit()
            logger.info(f"Processing complete for Document {doc_id}")

        except Exception as e:
            logger.error(f"Processing failed for Document {doc_id}: {str(e)}")
            
            session.rollback()
            
            doc.status = DocumentStatus.FAILED
            doc.error_message = str(e)
            session.add(doc)
            session.commit()