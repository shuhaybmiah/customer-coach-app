import logging
from typing import List, Dict, Any
from langchain_google_vertexai import ChatVertexAI
from langchain.prompts import PromptTemplate
from langchain.schema.output_parser import StrOutputParser
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

class QueryAnalysis(BaseModel):
    """Represents the analysis of a user's query"""
    query: str = Field(..., description="The original user query")
    intent: str = Field(..., description="The primary intent of the query")
    keywords: List[str] = Field(..., description="Critical keywords extracted from the query")
    hypothetical_answer: str = Field(..., description="A brief hypothetical answer for better search")

class AdvancedRAGUtils:
    """Utility class for advanced RAG operations"""

    def __init__(self, llm: ChatVertexAI):
        self.llm = llm
        self.query_analyzer_chain = self._create_query_analyzer_chain()

    def _create_query_analyzer_chain(self):
        """Creates the query analysis chain"""
        try:
            analyzer_prompt = PromptTemplate(
                input_variables=["question"],
                template="""You are an expert telecommunications analyst. Analyze this question: "{question}"

Return a JSON with these fields:
- "query": the original question
- "intent": classify as one of: Business Strategy, Data Analysis, Risk Assessment, Customer Behavior, Service Improvement
- "keywords": 3-5 most important keywords from the question
- "hypothetical_answer": a brief one-sentence answer to help find relevant documents

Example output:
{{"query": "What drives customer churn?", "intent": "Risk Assessment", "keywords": ["customer", "churn", "retention"], "hypothetical_answer": "Customer churn is driven by poor service quality and high prices"}}

Provide only the JSON response."""
            )

            # Create a simple chain that tries to get structured output
            chain = analyzer_prompt | self.llm | StrOutputParser()
            logger.info("Query analyzer chain created successfully")
            return chain

        except Exception as e:
            logger.error(f"Failed to create query analyzer chain: {e}")
            return None

    def analyze_query(self, question: str) -> QueryAnalysis:
        """Analyzes the user's query"""
        logger.info(f"Analyzing query: {question}")

        try:
            if self.query_analyzer_chain:
                result = self.query_analyzer_chain.invoke({"question": question})

                # Try to parse JSON response
                import json
                try:
                    parsed = json.loads(result)
                    return QueryAnalysis(
                        query=parsed.get("query", question),
                        intent=parsed.get("intent", "Data Analysis"),
                        keywords=parsed.get("keywords", question.split()[:3]),
                        hypothetical_answer=parsed.get("hypothetical_answer", f"Information about {question}")
                    )
                except json.JSONDecodeError:
                    logger.warning("Could not parse JSON from query analysis, using fallback")

        except Exception as e:
            logger.error(f"Query analysis failed: {e}")

        # Fallback analysis
        keywords = [word for word in question.split() if len(word) > 3][:5]
        intent = "Data Analysis"
        if any(word in question.lower() for word in ["churn", "retention", "risk"]):
            intent = "Risk Assessment"
        elif any(word in question.lower() for word in ["strategy", "pricing", "competition"]):
            intent = "Business Strategy"
        elif any(word in question.lower() for word in ["behavior", "segment", "demographic"]):
            intent = "Customer Behavior"
        elif any(word in question.lower() for word in ["improve", "service", "quality"]):
            intent = "Service Improvement"

        return QueryAnalysis(
            query=question,
            intent=intent,
            keywords=keywords,
            hypothetical_answer=f"Analysis of {question}"
        )

def simple_reranker(query_analysis: QueryAnalysis, documents: List[Any]) -> List[Any]:
    """Simple reranking based on keyword matches"""
    if not documents:
        return documents

    scored_docs = []
    keywords = [k.lower() for k in query_analysis.keywords]

    for doc in documents:
        content = doc.page_content.lower()
        score = 0

        # Score based on keyword matches
        for keyword in keywords:
            if keyword in content:
                score += content.count(keyword)

        # Boost if intent-related terms appear
        intent_terms = {
            "Risk Assessment": ["churn", "risk", "retention", "loss"],
            "Business Strategy": ["strategy", "pricing", "competition", "market"],
            "Customer Behavior": ["behavior", "segment", "demographic", "usage"],
            "Service Improvement": ["improve", "service", "quality", "satisfaction"],
            "Data Analysis": ["data", "analysis", "score", "metric"]
        }

        for term in intent_terms.get(query_analysis.intent, []):
            if term in content:
                score += 2

        if score > 0:
            doc.metadata['rerank_score'] = score
            scored_docs.append(doc)

    # Sort by score
    scored_docs.sort(key=lambda x: x.metadata.get('rerank_score', 0), reverse=True)
    return scored_docs[:7]  # Return top 7 documents
