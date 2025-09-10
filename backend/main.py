from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.api.chat import router as chat_router  # Fixed import path
from app.core.config import settings  # Fixed import path
import logging
import uvicorn
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Customer Coach RAG API",
    description="A RAG-powered Customer Coach for telecommunications insights",
    version="1.0.0"
)

# Determine allowed origins based on environment
FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:3000")
allowed_origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    FRONTEND_URL,
    "*"  # During development/testing - remove in strict production
]

# Configure CORS to allow frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include the chat router with RAG endpoints
app.include_router(chat_router, prefix="/api/v1", tags=["chat"])

@app.get("/")
async def root():
    """Root endpoint to verify the server is running"""
    return {
        "message": "Customer Coach RAG API is running!",
        "version": "1.0.0",
        "status": "active",
        "docs": "/docs",
        "endpoints": {
            "chat": "/api/v1/chat",
            "health": "/api/v1/health",
            "rag_status": "/api/v1/rag-status"
        }
    }

@app.get("/health")
async def health_check():
    """Simple health check endpoint"""
    return {"status": "healthy", "message": "RAG API is operational"}

if __name__ == "__main__":
    logger.info("🚀 Starting Customer Coach RAG API Server...")
    logger.info(f"📡 Server will run on {settings.api_host}:{settings.api_port}")
    logger.info("📋 Available endpoints:")
    logger.info("  - Root: /")
    logger.info("  - Chat (RAG): /api/v1/chat")
    logger.info("  - Health: /api/v1/health")
    logger.info("  - RAG Status: /api/v1/rag-status")
    logger.info("  - API Docs: /docs")

    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,  # Enable auto-reload for development
        log_level="info"
    )
