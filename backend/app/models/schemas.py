from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str
    timestamp: Optional[datetime] = None

class ChatRequest(BaseModel):
    message: str
    conversation_history: Optional[List[ChatMessage]] = []
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    message: str  # Changed from 'response' to 'message' to match RAG implementation
    sources: Optional[List[Dict[str, Any]]] = []
    confidence_score: Optional[float] = None
    session_id: str
    metadata: Optional[Dict[str, Any]] = {}  # Added metadata field for RAG tracking

class DocumentMetadata(BaseModel):
    filename: str
    upload_date: datetime
    file_size: int
    document_type: str
    page_count: Optional[int] = None

class DocumentChunk(BaseModel):
    content: str
    metadata: DocumentMetadata
    chunk_index: int
    embedding: Optional[List[float]] = None

class CustomerSegment(BaseModel):
    segment_name: str
    description: str
    characteristics: List[str]
    sub_segments: Optional[List[Dict[str, Any]]] = []

class CoachingPrompt(BaseModel):
    prompt_type: str  # "analysis", "strategy", "issue_resolution", "training"
    context: str
    customer_data: Optional[Dict[str, Any]] = None
    business_goals: Optional[List[str]] = []
