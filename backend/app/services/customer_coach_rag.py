import logging
from typing import List, Dict, Any
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from backend.app.services.document_processor import DocumentProcessor
from backend.app.services.web_search_service import EnhancedWebSearchService
from backend.app.services.advanced_rag_agents import IntelligentRAGOrchestrator
from backend.app.services.fast_rag_service import SpeedOptimizedRAG
from backend.app.models.schemas import ChatRequest, ChatResponse, CustomerSegment
from backend.app.core.config import settings
import uuid
import asyncio

class CustomerCoachRAG:
    def __init__(self):
        # Initialize without heavy operations
        self.document_processor = None
        self.web_search_service = EnhancedWebSearchService()
        self.intelligent_orchestrator = None
        self.speed_optimizer = None  # New fast processing system
        self.llm = None
        self.qa_chain = None
        self.customer_segments = self._initialize_customer_segments()
        self._initialized = False

        logging.info("Customer Coach RAG initialized with speed optimization (lazy loading enabled)")

    def _lazy_init(self):
        """Initialize heavy components only when needed"""
        if self._initialized:
            return

        try:
            # Initialize LLM with Gemini model and proper settings
            from langchain_google_vertexai import ChatVertexAI

            self.llm = ChatVertexAI(
                model_name=settings.vertex_ai_model,
                project=settings.google_cloud_project_id,
                location=settings.vertex_ai_location,
                temperature=settings.gemini_temperature,
                max_output_tokens=settings.gemini_max_output_tokens
                # Removed timeout parameter as it's causing warnings
            )

            # Initialize document processor with existing data
            self.document_processor = DocumentProcessor()
            self.document_processor._lazy_init()

            # Initialize both fast and detailed processing systems
            self.speed_optimizer = SpeedOptimizedRAG(self.document_processor)
            self.intelligent_orchestrator = IntelligentRAGOrchestrator(self.document_processor)

            self._initialized = True
            logging.info("RAG system initialized with both fast and detailed processing capabilities")

        except Exception as e:
            logging.warning(f"Could not initialize full RAG components: {e}")
            self._initialized = True

    def _initialize_customer_segments(self) -> Dict[str, CustomerSegment]:
        """Initialize the customer segments as defined in the requirements"""
        segments = {
            "tech_savvy_innovators": CustomerSegment(
                segment_name="Tech-Savvy Innovators",
                description="High income, predominantly urban, younger demographics (Gen Z & Millennials), early adopters of new technologies",
                characteristics=[
                    "High income", "Urban living", "Early technology adopters",
                    "Heavy device users", "Active on social media", "Value convenience and innovation"
                ],
                sub_segments=[
                    {
                        "name": "Streaming Gamers",
                        "description": "Young urban professionals (25-35), high income, heavy users of streaming services and gaming"
                    },
                    {
                        "name": "Home Tech Heroes",
                        "description": "High-income families (35-50), early adopters of smart home technology"
                    },
                    {
                        "name": "Mobile-First Professionals",
                        "description": "High-income professionals (25-45), heavy mobile users, frequent travellers"
                    }
                ]
            ),
            "mainstream_consumers": CustomerSegment(
                segment_name="Mainstream Consumers",
                description="Middle-income, diverse age range (Millennials, Gen X, some Baby Boomers), comfortable with existing technologies",
                characteristics=[
                    "Middle income", "Diverse age range", "Moderate technology usage",
                    "Value reliability and affordability", "Moderate social media usage"
                ],
                sub_segments=[
                    {
                        "name": "Smart Spend Families",
                        "description": "Middle-income families (30-50), value affordability and reliability"
                    },
                    {
                        "name": "Casual Streamers",
                        "description": "Middle-income individuals (35-55), moderate streaming service usage"
                    },
                    {
                        "name": "Reliable Communicators",
                        "description": "Middle-income individuals (50+), primarily use mobile phones for communication"
                    }
                ]
            ),
            "tech_hesitant_traditionalists": CustomerSegment(
                segment_name="Tech-hesitant Traditionalists",
                description="Lower income, diverse age range (older Millennials, Gen X, Baby Boomers, Silent Generation), less comfortable with technology",
                characteristics=[
                    "Lower income", "Less comfortable with technology", "Limited social media usage",
                    "Value simplicity and affordability", "Prefer traditional methods"
                ],
                sub_segments=[
                    {
                        "name": "Basic Communicators",
                        "description": "Lower-income individuals (55+), primarily use mobile phones for basic communication"
                    },
                    {
                        "name": "TV Viewers",
                        "description": "Lower-income individuals (60+), primarily watch traditional television"
                    }
                ]
            )
        }
        return segments

    def get_coaching_response(self, request: ChatRequest) -> ChatResponse:
        """Generate coaching response with speed-first approach"""
        self._lazy_init()

        session_id = request.session_id or str(uuid.uuid4())
        question = request.message
        chat_history = request.conversation_history or []

        try:
            logging.info(f"Processing question with speed-first approach: {question}")

            # Use fast processing first
            if self.speed_optimizer:
                # Run async fast processing
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)

                try:
                    response, sources, confidence = loop.run_until_complete(
                        self.speed_optimizer.get_coaching_response_fast(question, chat_history)
                    )

                    logging.info(f"Speed-optimized response generated with confidence: {confidence:.2f}")

                    # Only use detailed processing if fast response has very low confidence
                    if confidence < 0.4 and "Customer Coach Ready" in response:
                        logging.info("Fast response insufficient, trying detailed analysis")
                        return self._fallback_detailed_analysis(question, session_id, chat_history)

                    return ChatResponse(
                        response=response,
                        session_id=session_id,
                        sources=sources,
                        confidence_score=confidence
                    )

                finally:
                    loop.close()

            else:
                # Fallback to detailed analysis if speed optimizer unavailable
                return self._fallback_detailed_analysis(question, session_id, chat_history)

        except Exception as e:
            logging.error(f"Error in speed-optimized processing: {e}")
            # Emergency fast fallback
            return ChatResponse(
                response=self._create_instant_response(question),
                session_id=session_id,
                sources=[],
                confidence_score=0.5
            )

    def _fallback_detailed_analysis(self, question: str, session_id: str, chat_history: List) -> ChatResponse:
        """Fallback to detailed intelligent analysis when fast processing is insufficient"""

        try:
            if self.intelligent_orchestrator:
                response, sources, confidence = self.intelligent_orchestrator.get_intelligent_response(
                    question, chat_history
                )

                return ChatResponse(
                    response=response,
                    session_id=session_id,
                    sources=sources,
                    confidence_score=confidence
                )
            else:
                # Final fallback to basic processing
                return self._fallback_basic_rag(question, session_id, chat_history)

        except Exception as e:
            logging.error(f"Detailed analysis fallback failed: {e}")
            return ChatResponse(
                response=self._create_instant_response(question),
                session_id=session_id,
                sources=[],
                confidence_score=0.4
            )

    def _create_instant_response(self, question: str) -> str:
        """Generate a dynamic response using LLM for emergency fallback"""
        try:
            if self.llm:
                # Create a prompt for dynamic response generation
                fallback_prompt = f"""You are a customer strategy analyst. Provide a brief, specific analysis for this question: "{question}"

Generate a structured response with:
- Executive summary specific to the question
- Key considerations for different customer segments (Tech-Savvy Innovators, Mainstream Consumers, Tech-hesitant Traditionalists)
- Actionable recommendations relevant to the question
- Success metrics to track

Focus specifically on what the user is asking about. Keep it professional and actionable, around 300-400 words.
Use markdown formatting with ## for headings and bullet points."""

                response = self.llm.invoke(fallback_prompt)
                content = response.content if hasattr(response, 'content') else str(response)

                if len(content.strip()) > 100:
                    return content + "\n\n**Note**: Generated analysis - specific data may enhance accuracy."

        except Exception as e:
            logging.error(f"Dynamic fallback generation failed: {e}")

        # Final static fallback only if LLM fails completely
        return f"""## 🎯 **Analysis Request Received**

I understand you're asking about: "{question}"

**To provide the most accurate analysis, I would need:**
1. Specific customer data or context
2. Current baseline metrics
3. Target customer segments
4. Desired outcomes or KPIs

**General Approach:**
- Analyze impact across customer segments (Tech-Savvy Innovators, Mainstream Consumers, Tech-hesitant Traditionalists)
- Consider implementation strategies and timeline
- Define success metrics and monitoring approach
- Plan feedback loops and optimization cycles

**Next Steps**: Please provide additional context about your specific situation for a more detailed analysis."""
