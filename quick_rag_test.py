#!/usr/bin/env python3
"""
Quick RAG Verification Test - Confirms RAG works for multiple questions
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from backend.app.services.simplified_customer_coach import ProperRAGCustomerCoach
from backend.app.models.schemas import ChatRequest

def quick_rag_verification():
    """Quick test of 5 diverse questions to verify RAG is working"""

    print("🚀 QUICK RAG VERIFICATION TEST")
    print("=" * 50)

    # Initialize RAG system
    coach = ProperRAGCustomerCoach()
    coach.force_initialization()

    test_questions = [
        "What are the main customer satisfaction factors?",
        "How can we reduce customer churn?",
        "What pricing strategies work best?",
        "What do customers complain about most?",
        "How do different age groups behave?"
    ]

    success_count = 0
    total_docs_retrieved = 0

    for i, question in enumerate(test_questions, 1):
        print(f"\n🧪 Test {i}/5: {question}")

        try:
            request = ChatRequest(message=question, session_id=f"test_{i}")
            response = coach.get_coaching_response(request)

            rag_performed = response.metadata.get("rag_performed", False)
            docs_retrieved = response.metadata.get("documents_retrieved", 0)

            if rag_performed and docs_retrieved > 0:
                print(f"✅ SUCCESS - RAG: {rag_performed}, Docs: {docs_retrieved}")
                success_count += 1
                total_docs_retrieved += docs_retrieved
            else:
                print(f"❌ FAILED - RAG: {rag_performed}, Docs: {docs_retrieved}")

            # Show response preview
            preview = response.message[:150] + "..." if len(response.message) > 150 else response.message
            print(f"💬 {preview}")

        except Exception as e:
            print(f"❌ ERROR: {str(e)}")

    print(f"\n📊 RESULTS:")
    print(f"✅ Successful RAG operations: {success_count}/{len(test_questions)}")
    print(f"📚 Total documents retrieved: {total_docs_retrieved}")
    print(f"🎯 Success rate: {(success_count/len(test_questions)*100):.1f}%")

    if success_count == len(test_questions):
        print("\n🎊 PERFECT! RAG is working for ALL questions!")
        return True
    else:
        print(f"\n⚠️  {len(test_questions) - success_count} questions failed RAG")
        return False

if __name__ == "__main__":
    success = quick_rag_verification()
    exit(0 if success else 1)
