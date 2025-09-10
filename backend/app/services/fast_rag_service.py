import logging
import asyncio
from typing import List, Dict, Tuple
from concurrent.futures import ThreadPoolExecutor
from langchain_google_vertexai import ChatVertexAI
from langchain.schema import Document
from backend.app.services.document_processor import DocumentProcessor
from backend.app.services.web_search_service import EnhancedWebSearchService
from backend.app.core.config import settings
import time

class FastRAGOrchestrator:
    """High-speed RAG orchestrator with optimized processing and caching"""

    def __init__(self, document_processor: DocumentProcessor):
        self.document_processor = document_processor
        self.web_search_service = EnhancedWebSearchService()

        # Initialize LLM with optimized settings for speed
        self.llm = ChatVertexAI(
            model_name=settings.vertex_ai_model,
            project=settings.google_cloud_project_id,
            location=settings.vertex_ai_location,
            temperature=0.3,  # Slightly higher for more varied responses
            max_output_tokens=1024
            # Removed timeout parameter as it's causing warnings
        )

        # Thread pool for parallel processing
        self.executor = ThreadPoolExecutor(max_workers=3)

    def _format_fast_response(self, content: str, doc_count: int) -> str:
        """Format response with minimal processing"""
        if len(content.strip()) < 100:
            return self._get_basic_fallback("Insufficient response generated")

        # Add source attribution
        attribution = f"\n\n**Data Source**: Analysis based on {doc_count} internal documents and industry insights."
        return content + attribution

    async def get_fast_response(self, question: str) -> Tuple[str, List[Dict], float]:
        """Get optimized fast response with parallel processing"""
        start_time = time.time()

        # Always generate dynamic responses instead of using templates
        # Step 1: Parallel document retrieval and analysis
        retrieval_future = asyncio.create_task(self._fast_document_retrieval(question))

        # Step 2: Get documents with timeout
        try:
            documents = await asyncio.wait_for(retrieval_future, timeout=8.0)
        except asyncio.TimeoutError:
            logging.warning("Document retrieval timed out, using fallback")
            documents = []

        # Step 3: Always generate response based on the specific question
        if documents and len(documents) > 0:
            response = await self._generate_fast_response(question, documents)
            confidence = 0.8
        else:
            # Generate response using web search and LLM for unknown topics
            response = await self._generate_contextual_fallback(question)
            confidence = 0.6

        # Convert documents to sources format
        sources = [{"content": doc.page_content[:200] + "...", "metadata": doc.metadata}
                  for doc in documents[:3]]

        processing_time = time.time() - start_time
        logging.info(f"Dynamic response generated in {processing_time:.2f} seconds")

        return response, sources, confidence

    async def _fast_document_retrieval(self, question: str) -> List[Document]:
        """Optimized document retrieval with reduced search complexity"""
        if not self.document_processor.vector_store:
            return []

        try:
            # Single optimized search instead of multiple expanded queries
            docs = self.document_processor.vector_store.similarity_search(question, k=3)

            # Quick relevance filtering
            relevant_docs = []
            question_keywords = set(question.lower().split())

            for doc in docs:
                # Count keyword matches for relevance
                content_keywords = set(doc.page_content.lower().split())
                overlap = len(question_keywords.intersection(content_keywords))

                if overlap > 0:  # Any keyword match
                    relevant_docs.append(doc)

            return relevant_docs[:3]  # Return top 3 most relevant

        except Exception as e:
            logging.error(f"Fast document retrieval failed: {e}")
            return []

    async def _generate_fast_response(self, question: str, documents: List[Document]) -> str:
        """Generate response quickly using streamlined prompting with question-specific analysis"""

        # Combine document content efficiently
        context = "\n".join([doc.page_content[:500] for doc in documents[:3]])

        # Enhanced prompt that focuses on the specific question
        fast_prompt = f"""You are a customer strategy analyst. Answer this specific question using the provided data: "{question}"

Available Data:
{context}

Instructions:
1. Focus specifically on what the user is asking about
2. Use actual data and insights from the provided context
3. Provide segment-specific analysis (Tech-Savvy Innovators, Mainstream Consumers, Tech-hesitant Traditionalists)
4. Include specific metrics and recommendations when available
5. Structure with clear headings using ## and bullet points
6. Keep response focused and actionable (300-500 words)
7. If the question asks about a specific scenario, tailor the response to that exact scenario

Response:"""

        try:
            # Use asyncio for non-blocking LLM call
            response = await asyncio.get_event_loop().run_in_executor(
                self.executor,
                lambda: self.llm.invoke(fast_prompt)
            )

            content = response.content if hasattr(response, 'content') else str(response)

            # Ensure we have a substantial response
            if len(content.strip()) < 150:
                return await self._generate_contextual_fallback(question)

            return self._format_fast_response(content, len(documents))

        except Exception as e:
            logging.error(f"Fast response generation failed: {e}")
            return await self._generate_contextual_fallback(question)

    async def _generate_contextual_fallback(self, question: str) -> str:
        """Generate a fallback response using web search and LLM for unknown topics"""
        try:
            web_data = self.web_search_service.search_with_tiered_sources(question)

            if web_data and web_data.get('has_web_data'):
                web_disclaimer = "\n\n**Note**: Analysis supplemented with external industry research."
                return web_data.get('web_answer', self._get_basic_fallback(question)) + web_disclaimer
        except Exception as e:
            logging.error(f"Web search fallback failed: {e}")

        return self._get_basic_fallback(question)

    def _get_basic_fallback(self, question: str) -> str:
        """Final fallback for when all else fails"""
        return f"""## 🎯 **Analysis Request Received**

I understand you're asking about: "{question}"

**To provide the most accurate analysis, I would need:**
1. Specific customer data or context
2. Current baseline metrics
3. Target customer segments
4. Desired outcomes or KPIs

**General Approach:**
- Segment customers by behavior and preferences
- Analyze impact across different customer groups  
- Develop targeted strategies for each segment
- Implement with measurement and feedback loops

**Next Steps**: Please provide additional context about your specific situation for a more detailed analysis."""




class SpeedOptimizedRAG:
    """Main class that combines fast processing with quality responses"""

    def __init__(self, document_processor: DocumentProcessor):
        self.document_processor = document_processor
        self.fast_orchestrator = FastRAGOrchestrator(document_processor)
        self.web_search_service = EnhancedWebSearchService()

    async def get_coaching_response_fast(self, question: str, conversation_history: List = None) -> Tuple[str, List[Dict], float]:
        """Main entry point for fast coaching responses"""
        start_time = time.time()

        try:
            # Primary: Fast internal processing
            response, sources, confidence = await self.fast_orchestrator.get_fast_response(question)

            # Only use web search if confidence is very low AND response is clearly insufficient
            if confidence < 0.4 and len(response) < 200:
                logging.info("Supplementing with web search due to very low confidence")
                web_data = self.web_search_service.search_with_tiered_sources(question)

                if web_data and web_data.get('has_web_data'):
                    web_disclaimer = "\n\n**Note**: Supplemented with external industry research."
                    response = web_data.get('web_answer', response) + web_disclaimer
                    confidence = 0.7

            total_time = time.time() - start_time
            logging.info(f"Total response time: {total_time:.2f} seconds")

            return response, sources, confidence

        except Exception as e:
            logging.error(f"Fast coaching response failed: {e}")
            # Ultra-fast emergency fallback
            return """## 🎯 **Customer Coach Ready**

I'm here to help with customer strategy and insights. For the most accurate analysis, please provide:

1. **Specific Context**: What customer challenge are you facing?
2. **Target Segment**: Which customers are you focusing on?
3. **Success Metrics**: What outcomes do you want to achieve?

I can provide insights on customer satisfaction, pricing strategies, service improvements, and segment-specific recommendations.""", [], 0.5
