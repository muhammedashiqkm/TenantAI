from datetime import datetime
import enum
from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship, Column
from pgvector.sqlalchemy import Vector


class DocumentStatus(str, enum.Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    
class SourceDocument(SQLModel, table=True):
    __tablename__ = "source_documents"

    id: Optional[int] = Field(default=None, primary_key=True)
    company_id: int = Field(foreign_key="companies.id", index=True)
    filename: str = Field(max_length=255)
    display_name: str = Field(max_length=255)
    status: DocumentStatus = Field(default=DocumentStatus.PENDING, index=True)
    error_message: Optional[str] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    chunks: List["DocumentChunk"] = Relationship(back_populates="document", sa_relationship_kwargs={"cascade": "all, delete"})


class DocumentChunk(SQLModel, table=True):
    __tablename__ = "document_chunks"

    id: Optional[int] = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="source_documents.id", index=True)
    company_id: int = Field(foreign_key="companies.id", index=True)
    content: str = Field()
    embedding: List[float] = Field(sa_column=Column(Vector(768)))
    document: Optional[SourceDocument] = Relationship(back_populates="chunks")