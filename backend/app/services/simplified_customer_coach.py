import logging
import uuid
from typing import List, Dict, Any, Optional
from langchain_google_vertexai import ChatVertexAI
from langchain.prompts import PromptTemplate
from langchain.schema.output_parser import StrOutputParser
from app.models.schemas import ChatRequest, ChatResponse  # Fixed import
from app.services.document_processor import DocumentProcessor  # Fixed import
from app.core.config import settings  # Fixed import

logger = logging.getLogger(__name__)

class ProperRAGCustomerCoach:
    """
    Simplified but robust RAG system that ensures every question gets processed with retrieval
    """

    def __init__(self):
        self.document_processor = None
        self.llm = None
        self.rag_chain = None
        self._initialized = False
        logger.info("RAG Customer Coach initialized")

    def _initialize_llm(self) -> Optional[ChatVertexAI]:
        """Initialize LLM with models that are actually available in this project"""
        # Based on previous successful logs, these models work in your project
        models_to_try = [
            "gemini-2.0-flash-exp",  # This was working in your previous tests
            "gemini-1.5-pro",       # Also mentioned in logs as available
            "gemini-1.5-flash",     # Another fallback option
        ]

        for model_name in models_to_try:
            try:
                logger.info(f"Attempting to initialize LLM with model: {model_name}")
                llm = ChatVertexAI(
                    model_name=model_name,
                    project=settings.google_cloud_project_id,
                    location=settings.vertex_ai_location,
                    temperature=0.7,
                    max_output_tokens=2048
                )
                # Test the model with a simple query to ensure it works
                test_response = llm.invoke("Hello")
                logger.info(f"✅ Successfully initialized and tested LLM: {model_name}")
                return llm
            except Exception as e:
                logger.warning(f"❌ Failed to initialize {model_name}: {e}")
                continue

        logger.error("❌ All LLM models failed to initialize")
        return None

    def _create_rag_chain(self):
        """Create the RAG processing chain"""
        prompt_template = PromptTemplate(
            input_variables=["context", "question"],
            template="""You are an expert Telecommunications Strategy Analyst and Customer Experience Coach.

Based on the customer research documents provided below, answer the following question with detailed, data-driven insights.

CUSTOMER RESEARCH CONTEXT:
{context}

QUESTION: {question}

INSTRUCTIONS:
1. **Executive Summary**: Start with a clear 2-3 sentence summary of key findings
2. **Data Analysis**: Extract and cite specific data points, percentages, and trends from the context
3. **Strategic Insights**: Explain what the data means for the business
4. **Customer Impact**: Describe how this affects different customer segments
5. **Actionable Recommendations**: Provide 3-5 specific, implementable recommendations
6. **Risk Assessment**: Identify potential risks or challenges

Use markdown formatting with headings, bullet points, and bold text for clarity.
Base your response entirely on the provided context - if information is missing, acknowledge this.

RESPONSE:"""
        )

        self.rag_chain = prompt_template | self.llm | StrOutputParser()
        logger.info("RAG chain created successfully")

    def _lazy_init(self):
        """Initialize all components"""
        if self._initialized:
            return

        try:
            logger.info("Starting RAG system initialization...")

            # Initialize LLM
            self.llm = self._initialize_llm()
            if not self.llm:
                raise RuntimeError("Could not initialize LLM")

            # Initialize Document Processor
            self.document_processor = DocumentProcessor()
            self.document_processor._lazy_init()

            # Create RAG chain
            self._create_rag_chain()

            self._initialized = True
            logger.info("RAG system initialization completed successfully")

        except Exception as e:
            logger.error(f"RAG initialization failed: {e}", exc_info=True)
            self._initialized = False
            raise

    def get_coaching_response(self, request: ChatRequest) -> ChatResponse:
        """Process question with guaranteed RAG retrieval"""
        session_id = request.session_id or str(uuid.uuid4())
        question = request.message

        logger.info(f"🔍 RAG REQUEST: '{question}' (Session: {session_id})")

        try:
            # Ensure system is initialized
            if not self._initialized:
                self._lazy_init()

            if not self.is_ready():
                return self._create_error_response(
                    question, session_id,
                    "RAG system is not ready. Please check your Google Cloud configuration."
                )

            # STEP 1: Retrieve relevant documents (MANDATORY)
            logger.info("🔍 Starting document retrieval...")
            retrieved_docs = self.document_processor.get_relevant_documents(question, k=7)

            if not retrieved_docs:
                # Try alternative search strategies
                logger.warning("No documents found with primary search, trying alternatives...")
                alternative_queries = [
                    f"customer {question}",
                    f"telecommunications {question}",
                    " ".join([word for word in question.split() if len(word) > 3])
                ]

                for alt_query in alternative_queries:
                    retrieved_docs = self.document_processor.get_relevant_documents(alt_query, k=5)
                    if retrieved_docs:
                        logger.info(f"Found {len(retrieved_docs)} documents with alternative query: '{alt_query}'")
                        break

                if not retrieved_docs:
                    # Last resort - get any customer-related documents
                    retrieved_docs = self.document_processor.get_relevant_documents("customer satisfaction", k=3)
                    logger.warning(f"Using fallback search - found {len(retrieved_docs)} documents")

            logger.info(f"✅ Retrieved {len(retrieved_docs)} documents for RAG processing")

            # STEP 2: Format context from retrieved documents
            if retrieved_docs:
                context_parts = []
                for i, doc in enumerate(retrieved_docs):
                    source = doc.metadata.get('source_file', 'Unknown Source')
                    context_parts.append(f"**Document {i+1} (Source: {source}):**\n{doc.page_content}")
                context = "\n\n---\n\n".join(context_parts)
            else:
                context = "No relevant documents found in the knowledge base."
                logger.warning("No documents available for context")

            # STEP 3: Generate response using RAG chain
            logger.info("🧠 Generating intelligent response...")
            response_message = self.rag_chain.invoke({
                "context": context,
                "question": question
            })

            logger.info("✅ RAG response generated successfully")

            # Create response with metadata
            return ChatResponse(
                message=response_message,
                session_id=session_id,
                metadata={
                    "rag_performed": True,
                    "documents_retrieved": len(retrieved_docs),
                    "source_files": list(set(doc.metadata.get('source_file', 'unknown') for doc in retrieved_docs)),
                    "llm_model": getattr(self.llm, 'model_name', 'unknown'),
                    "context_length": len(context),
                    "processing_successful": True
                }
            )

        except Exception as e:
            logger.error(f"❌ RAG processing failed for '{question}': {e}", exc_info=True)
            return self._create_error_response(question, session_id, str(e))

    def _create_error_response(self, question: str, session_id: str, error_msg: str) -> ChatResponse:
        """Create standardized error response"""
        return ChatResponse(
            message=f"I apologize, but I encountered an error processing your question: '{question}'. Error: {error_msg}. Please try again or contact support if the issue persists.",
            session_id=session_id,
            metadata={
                "rag_performed": False,
                "system_error": True,
                "error_message": error_msg,
                "documents_retrieved": 0
            }
        )

    def force_initialization(self) -> bool:
        """Force system re-initialization"""
        logger.info("🔄 Forcing RAG system re-initialization")
        self._initialized = False
        try:
            self._lazy_init()
            return self.is_ready()
        except Exception as e:
            logger.error(f"Forced initialization failed: {e}")
            return False

    def is_ready(self) -> bool:
        """Check if system is ready for processing"""
        return (self._initialized and
                self.llm is not None and
                self.document_processor is not None and
                self.rag_chain is not None)

    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        status = {
            "initialized": self._initialized,
            "llm_ready": self.llm is not None,
            "document_processor_ready": self.document_processor is not None,
            "rag_chain_ready": self.rag_chain is not None,
            "overall_ready": self.is_ready()
        }

        if self.document_processor:
            try:
                doc_stats = self.document_processor.get_document_stats()
                status.update(doc_stats)
            except Exception as e:
                status["document_stats_error"] = str(e)

        return status
