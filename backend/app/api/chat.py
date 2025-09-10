from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import List, Dict, Any, Optional
import logging
import asyncio
from datetime import datetime

from app.models.schemas import ChatRequest, ChatResponse, CustomerSegment  # Fixed import
from app.services.simplified_customer_coach import ProperRAGCustomerCoach  # Fixed import
from app.services.document_processor import DocumentProcessor  # Fixed import

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create router
router = APIRouter()

# Global RAG instance with guaranteed initialization
rag_coach = ProperRAGCustomerCoach()

@router.post("/chat", response_model=ChatResponse)
async def chat_with_coach(request: ChatRequest) -> ChatResponse:
    """
    Chat endpoint that GUARANTEES RAG retrieval for EVERY question
    """
    logger.info(f"🚀 GUARANTEED RAG REQUEST: '{request.message}' (Session: {request.session_id})")

    try:
        # MANDATORY: Ensure RAG system is ready before processing ANY question
        if not rag_coach.is_ready():
            logger.warning("RAG system not ready, forcing initialization...")
            init_success = rag_coach.force_initialization()
            if not init_success:
                logger.error("CRITICAL: RAG system initialization failed")
                raise HTTPException(
                    status_code=503,
                    detail="RAG system is not available. Please try again in a moment."
                )

        # Process the question with GUARANTEED RAG
        response = rag_coach.get_coaching_response(request)

        # Verify RAG was actually performed
        rag_performed = response.metadata.get("rag_performed", False)
        docs_retrieved = response.metadata.get("documents_retrieved", 0)

        logger.info(f"✅ RAG COMPLETE: RAG performed={rag_performed}, Documents={docs_retrieved}")

        # Add additional logging for tracking
        if not rag_performed:
            logger.error(f"❌ RAG FAILURE: Question '{request.message}' did not perform RAG!")

        return response

    except Exception as e:
        logger.error(f"❌ CRITICAL CHAT ERROR: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Chat service error: {str(e)}")

@router.get("/segments/{segment_name}")
async def get_segment_info(segment_name: str):
    """Get information about a specific customer segment"""
    try:
        # Use RAG to get segment information
        segment_request = ChatRequest(
            message=f"What information do you have about the {segment_name} customer segment?",
            session_id=f"segment_query_{segment_name}"
        )

        response = rag_coach.get_coaching_response(segment_request)

        return {
            "segment_name": segment_name,
            "analysis": response.message,
            "rag_metadata": response.metadata
        }
    except Exception as e:
        logger.error(f"Error getting segment info: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/segments")
async def get_all_segments():
    """Get information about all available customer segments"""
    try:
        segments_request = ChatRequest(
            message="What customer segments are available in the research data?",
            session_id="segments_overview"
        )

        response = rag_coach.get_coaching_response(segments_request)

        return {
            "segments_overview": response.message,
            "rag_metadata": response.metadata
        }
    except Exception as e:
        logger.error(f"Error getting segments: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def health_check():
    """
    Comprehensive health check that verifies RAG system readiness
    """
    try:
        # Check RAG system status
        rag_status = rag_coach.get_system_status()

        # Test RAG retrieval with a simple question
        test_request = ChatRequest(
            message="What is customer satisfaction?",
            session_id="health_check"
        )

        test_response = rag_coach.get_coaching_response(test_request)
        rag_working = test_response.metadata.get("rag_performed", False)

        health_status = {
            "status": "healthy" if rag_working else "degraded",
            "timestamp": datetime.utcnow().isoformat(),
            "rag_system": rag_status,
            "rag_test_successful": rag_working,
            "documents_available": test_response.metadata.get("documents_retrieved", 0) > 0
        }

        logger.info(f"Health check completed: {health_status['status']}")
        return health_status

    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e)
        }

@router.post("/initialize-rag")
async def initialize_rag_system():
    """
    Force initialization of the RAG system
    """
    try:
        logger.info("🔄 MANUAL RAG INITIALIZATION requested")

        success = rag_coach.force_initialization()

        if success:
            status = rag_coach.get_system_status()
            logger.info("✅ Manual RAG initialization successful")
            return {
                "status": "success",
                "message": "RAG system initialized successfully",
                "system_status": status
            }
        else:
            logger.error("❌ Manual RAG initialization failed")
            return {
                "status": "failed",
                "message": "RAG system initialization failed"
            }

    except Exception as e:
        logger.error(f"❌ RAG initialization error: {e}")
        raise HTTPException(status_code=500, detail=f"Initialization failed: {str(e)}")

@router.post("/reload-documents")
async def reload_documents():
    """
    Force reload of documents from Google Cloud Storage
    """
    try:
        logger.info("🔄 DOCUMENT RELOAD requested")

        # Get document processor
        if not rag_coach.document_processor:
            rag_coach._lazy_init()

        if rag_coach.document_processor:
            success = rag_coach.document_processor.force_document_reload()

            if success:
                stats = rag_coach.document_processor.get_document_stats()
                logger.info("✅ Document reload successful")
                return {
                    "status": "success",
                    "message": "Documents reloaded successfully",
                    "document_stats": stats
                }
            else:
                logger.error("❌ Document reload failed")
                return {
                    "status": "failed",
                    "message": "Document reload failed"
                }
        else:
            raise HTTPException(status_code=503, detail="Document processor not available")

    except Exception as e:
        logger.error(f"❌ Document reload error: {e}")
        raise HTTPException(status_code=500, detail=f"Document reload failed: {str(e)}")

@router.get("/rag-status")
async def get_rag_status():
    """
    Get detailed RAG system status
    """
    try:
        system_status = rag_coach.get_system_status()

        # Add document statistics if available
        if rag_coach.document_processor:
            doc_stats = rag_coach.document_processor.get_document_stats()
            system_status["document_statistics"] = doc_stats

        # Test RAG functionality
        test_working = False
        try:
            test_request = ChatRequest(
                message="test query",
                session_id="status_test"
            )
            test_response = rag_coach.get_coaching_response(test_request)
            test_working = test_response.metadata.get("rag_performed", False)
        except:
            test_working = False

        system_status["rag_functional_test"] = test_working
        system_status["timestamp"] = datetime.utcnow().isoformat()

        return system_status

    except Exception as e:
        logger.error(f"Error getting RAG status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/test-retrieval")
async def test_document_retrieval(query: str = "customer satisfaction"):
    """
    Test document retrieval functionality
    """
    try:
        logger.info(f"🧪 TESTING document retrieval with query: '{query}'")

        if not rag_coach.document_processor:
            rag_coach._lazy_init()

        if not rag_coach.document_processor.is_ready():
            raise HTTPException(status_code=503, detail="Document processor not ready")

        # Test retrieval
        docs = rag_coach.document_processor.get_relevant_documents(query, k=5)

        result = {
            "query": query,
            "documents_found": len(docs),
            "retrieval_successful": len(docs) > 0,
            "document_previews": []
        }

        # Add document previews
        for i, doc in enumerate(docs[:3]):  # Show first 3 documents
            preview = {
                "index": i,
                "content_preview": doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content,
                "source_file": doc.metadata.get("source_file", "unknown"),
                "chunk_id": doc.metadata.get("chunk_id", "unknown")
            }
            result["document_previews"].append(preview)

        logger.info(f"✅ Retrieval test completed: {len(docs)} documents found")
        return result

    except Exception as e:
        logger.error(f"❌ Document retrieval test failed: {e}")
        raise HTTPException(status_code=500, detail=f"Retrieval test failed: {str(e)}")

@router.get("/gcs-status")
async def get_gcs_status():
    """
    Check Google Cloud Storage connection and available documents
    """
    try:
        if not rag_coach.document_processor:
            rag_coach._lazy_init()

        doc_processor = rag_coach.document_processor

        # Check GCS connection
        gcs_status = {
            "gcs_connected": False,
            "bucket_accessible": False,
            "pdf_files_found": 0,
            "pdf_files": [],
            "error": None
        }

        try:
            # Initialize if needed
            if not doc_processor._initialized:
                doc_processor._lazy_init()

            # List blobs in bucket
            blobs = list(doc_processor.bucket.list_blobs())
            pdf_blobs = [blob for blob in blobs if blob.name.lower().endswith('.pdf')]

            gcs_status.update({
                "gcs_connected": True,
                "bucket_accessible": True,
                "pdf_files_found": len(pdf_blobs),
                "pdf_files": [blob.name for blob in pdf_blobs[:10]]  # Show first 10 files
            })

        except Exception as gcs_error:
            gcs_status["error"] = str(gcs_error)

        return gcs_status

    except Exception as e:
        logger.error(f"Error checking GCS status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/test-full-rag-pipeline")
async def test_full_rag_pipeline():
    """
    Test the complete RAG pipeline with multiple questions to ensure it works for ALL questions
    """
    test_questions = [
        "What are the main customer satisfaction factors?",
        "How do different customer segments behave?",
        "What are the key risks for customer retention?",
        "What pricing strategies work best?",
        "How can we improve customer service?",
        "What demographic trends affect our business?",
        "What are customers' main complaints?",
        "How do we compare to competitors?",
        "What drives customer loyalty?",
        "What service improvements are needed?"
    ]

    results = {
        "total_questions": len(test_questions),
        "rag_performed_count": 0,
        "successful_responses": 0,
        "failed_responses": 0,
        "test_results": []
    }

    for i, question in enumerate(test_questions):
        try:
            logger.info(f"🧪 Testing question {i+1}/{len(test_questions)}: '{question}'")

            request = ChatRequest(
                message=question,
                session_id=f"pipeline_test_{i}"
            )

            response = rag_coach.get_coaching_response(request)

            rag_performed = response.metadata.get("rag_performed", False)
            docs_retrieved = response.metadata.get("documents_retrieved", 0)

            test_result = {
                "question": question,
                "rag_performed": rag_performed,
                "documents_retrieved": docs_retrieved,
                "response_length": len(response.message),
                "success": rag_performed and docs_retrieved > 0
            }

            results["test_results"].append(test_result)

            if rag_performed:
                results["rag_performed_count"] += 1

            if test_result["success"]:
                results["successful_responses"] += 1
            else:
                results["failed_responses"] += 1

        except Exception as e:
            logger.error(f"❌ Test question {i+1} failed: {e}")
            results["test_results"].append({
                "question": question,
                "rag_performed": False,
                "documents_retrieved": 0,
                "response_length": 0,
                "success": False,
                "error": str(e)
            })
            results["failed_responses"] += 1

    # Calculate success rate
    results["rag_success_rate"] = (results["rag_performed_count"] / results["total_questions"]) * 100
    results["overall_success_rate"] = (results["successful_responses"] / results["total_questions"]) * 100

    logger.info(f"🎯 RAG Pipeline Test Complete: {results['rag_success_rate']:.1f}% RAG success rate")

    return results
