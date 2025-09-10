import logging
from typing import List, Dict, Any
from langchain_google_vertexai import ChatVertexAI
from langchain.prompts import PromptTemplate
from langchain.schema.output_parser import StrOutputParser
from backend.app.services.document_processor import DocumentProcessor
from backend.app.services.advanced_rag_utilities import AdvancedRAGUtils, simple_reranker

logger = logging.getLogger(__name__)

class RAGSystem:
    """
    Simplified but intelligent RAG system that orchestrates the entire pipeline
    """
    def __init__(self, document_processor: DocumentProcessor, llm: ChatVertexAI):
        self.document_processor = document_processor
        self.llm = llm
        self.advanced_rag_utils = AdvancedRAGUtils(llm)
        self.synthesis_chain = self._create_synthesis_chain()

    def _create_synthesis_chain(self):
        """Creates the final synthesis chain"""
        synthesis_prompt = PromptTemplate(
            input_variables=["context", "question", "intent"],
            template="""You are a world-class Telecommunications Strategy Analyst and Customer Experience Expert.

QUESTION: {question}
IDENTIFIED INTENT: {intent}

CONTEXT FROM CUSTOMER RESEARCH DOCUMENTS:
{context}

Your task is to provide a comprehensive, data-driven coaching response based on the provided context.

ANALYSIS FRAMEWORK:
1. **Executive Summary**: Start with a clear 2-3 sentence summary of your key findings
2. **Data Insights**: Extract specific data points, percentages, and trends from the context
3. **Strategic Analysis**: Analyze what the data means for the business
4. **Customer Impact**: Explain how this affects different customer segments
5. **Actionable Recommendations**: Provide 3-5 specific, implementable recommendations
6. **Risk Considerations**: Identify potential risks or challenges

RESPONSE REQUIREMENTS:
- Use specific data from the context (cite percentages, numbers, trends)
- Structure your response with clear markdown headings
- Be authoritative and confident in your analysis
- Focus on actionable insights, not generic advice
- If the context lacks specific information, acknowledge this and suggest next steps

Generate your comprehensive analysis now:"""
        )

        return synthesis_prompt | self.llm | StrOutputParser()

    def get_response(self, question: str) -> Dict[str, Any]:
        """Main method to get intelligent RAG response"""
        logger.info(f"Processing RAG request: {question}")

        try:
            # Step 1: Analyze the query
            query_analysis = self.advanced_rag_utils.analyze_query(question)
            logger.info(f"Query analysis complete - Intent: {query_analysis.intent}")

            # Step 2: Multi-vector document retrieval
            search_queries = [
                question,
                query_analysis.hypothetical_answer,
            ] + query_analysis.keywords[:3]  # Limit keywords to avoid too many searches

            retrieved_docs = []
            for query in search_queries:
                if query and query.strip():
                    docs = self.document_processor.get_relevant_documents(query, k=4)
                    retrieved_docs.extend(docs)

            # Remove duplicates
            unique_docs = {}
            for doc in retrieved_docs:
                doc_id = doc.metadata.get('chunk_id', doc.page_content[:100])
                if doc_id not in unique_docs:
                    unique_docs[doc_id] = doc

            unique_docs_list = list(unique_docs.values())
            logger.info(f"Retrieved {len(unique_docs_list)} unique documents")

            # Step 3: Re-rank documents
            if unique_docs_list:
                reranked_docs = simple_reranker(query_analysis, unique_docs_list)
                logger.info(f"Re-ranked to {len(reranked_docs)} top documents")
            else:
                reranked_docs = []
                logger.warning("No documents retrieved for any search queries")

            # Step 4: Prepare context
            if reranked_docs:
                context_parts = []
                for i, doc in enumerate(reranked_docs):
                    score = doc.metadata.get('rerank_score', 'N/A')
                    source = doc.metadata.get('source_file', 'Unknown')
                    context_parts.append(f"**Document {i+1} (Score: {score}, Source: {source})**\n{doc.page_content}")

                context = "\n\n---\n\n".join(context_parts)
            else:
                context = "No relevant documents found in the knowledge base."

            # Step 5: Generate response
            response_message = self.synthesis_chain.invoke({
                "context": context,
                "question": question,
                "intent": query_analysis.intent
            })

            logger.info("RAG response generated successfully")

            return {
                "message": response_message,
                "metadata": {
                    "rag_performed": True,
                    "intent_recognized": query_analysis.intent,
                    "keywords_used": query_analysis.keywords,
                    "retrieved_docs_count": len(unique_docs_list),
                    "reranked_docs_count": len(reranked_docs),
                    "source_files": list(set(doc.metadata.get('source_file', 'unknown') for doc in reranked_docs)),
                    "has_context": len(reranked_docs) > 0
                }
            }

        except Exception as e:
            logger.error(f"RAG pipeline failed: {e}", exc_info=True)

            # Fallback response
            return {
                "message": f"I apologize, but I encountered an error while processing your question: '{question}'. The error was: {str(e)}. Please try rephrasing your question or contact support if the issue persists.",
                "metadata": {
                    "rag_performed": False,
                    "error": str(e),
                    "fallback_used": True
                }
            }
