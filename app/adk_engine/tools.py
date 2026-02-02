import logging
from typing import Optional
from sqlmodel import select, Session
from pgvector.sqlalchemy import Vector

from google.adk.tools import FunctionTool, ToolContext

from google import genai
from google.genai import types

from app.core.database import engine
from app.core.config import settings
from app.models.document import DocumentChunk

logger = logging.getLogger("app")

_client: Optional[genai.Client] = None

def get_google_client() -> genai.Client:
    """Singleton pattern to initialize Google Client only when needed."""
    global _client
    if _client is None:
        if not settings.GOOGLE_API_KEY:
            raise ValueError("GOOGLE_API_KEY is not set in configuration.")
        _client = genai.Client(api_key=settings.GOOGLE_API_KEY)
    return _client

def retrieve_company_knowledge(query: str, tool_context: ToolContext) -> str:
    """
    Searches the company's internal knowledge base for information relevant to the query.
    
    Args:
        query (str): The specific question, keyword, or topic to search for.
    
    Returns:
        str: A summary of found documents or a message stating no info was found.
    """
    try:
        # 1. Secure Context Extraction
        company_id = getattr(tool_context, 'user_id', None)
        
        if not company_id and tool_context.state:
            company_id = tool_context.state.get("company_id")

        if not company_id:
            logger.error(f"RAG Tool Security Alert: Missing company_id. Context: {tool_context}")
            return "Error: Security context missing. Cannot access company data."

        logger.info(f"Performing RAG Search for Company ID: {company_id} | Query: {query[:50]}...")

        # 2. Generate Embedding (MUST MATCH INGESTION MODEL)
        client = get_google_client()
        embed_response = client.models.embed_content(
            model=settings.GOOGLE_EMBEDING_MODEL, 
            contents=query,
            config=types.EmbedContentConfig(
                output_dimensionality=768 
            )
        )
        
        if not embed_response.embeddings:
            return "Error: Failed to generate search query embedding."
            
        query_vector = embed_response.embeddings[0].values

        # 3. Vector Search
        with Session(engine) as session:
            statement = (
                select(DocumentChunk)
                .where(DocumentChunk.company_id == int(company_id)) 
                .order_by(DocumentChunk.embedding.l2_distance(query_vector))
                .limit(5)
            )
            results = session.exec(statement).all()

        if not results:
            return "No relevant internal documents found for this query."

        # 4. Format Results
        context_parts = []
        for i, chunk in enumerate(results, 1):
            source_info = f"[Source {i}]"
            context_parts.append(f"{source_info}: {chunk.content}")

        context_text = "\n\n".join(context_parts)
        
        return f"Found the following relevant information:\n{context_text}"

    except ValueError as ve:
        logger.error(f"RAG Configuration Error: {ve}")
        return "System configuration error: Search service unavailable."
    except Exception as e:
        logger.error(f"RAG Tool Unexpected Error: {str(e)}")
        return "An unexpected error occurred while searching the knowledge base."

retrieve_knowledge_tool = FunctionTool(
    func=retrieve_company_knowledge
)