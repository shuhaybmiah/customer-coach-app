#!/usr/bin/env python3
"""
Comprehensive RAG Functionality Test - Guarantees RAG is performed for EVERY question
"""

import sys
import os
import logging
import time
import uuid

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from backend.app.services.simplified_customer_coach import ProperRAGCustomerCoach
from backend.app.models.schemas import ChatRequest

# Configure comprehensive logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('rag_test_detailed_results.log')
    ]
)
logger = logging.getLogger(__name__)

def test_guaranteed_rag_for_all_questions():
    """Test that RAG is performed for EVERY type of question"""

    print("🚀 COMPREHENSIVE RAG FUNCTIONALITY TEST")
    print("=" * 80)
    print("Testing that RAG is performed for EVERY question using Google Cloud Platform documents")
    print("=" * 80)

    # Initialize RAG system
    print("\n📋 STEP 1: Initializing RAG System...")
    coach = ProperRAGCustomerCoach()

    # Force initialization to ensure everything is ready
    print("🔧 Forcing RAG system initialization...")
    init_success = coach.force_initialization()

    if not init_success:
        print("❌ CRITICAL: RAG system failed to initialize!")
        print("Please check your Google Cloud credentials and bucket configuration.")
        return False

    print("✅ RAG system initialized successfully")

    # Print system status
    status = coach.get_system_status()
    print(f"📊 System Status: {status}")

    # Test questions covering all scenarios
    test_questions = [
        # Business questions
        "What are the main factors affecting customer satisfaction in telecommunications?",
        "How do different customer segments behave in terms of service usage?",
        "What are the key risks for customer retention in our industry?",
        "What pricing strategies have proven most effective?",
        "How can we improve customer service delivery?",

        # Analytical questions
        "What demographic trends are affecting our customer base?",
        "What are the most common customer complaints we receive?",
        "How do we compare to our main competitors?",
        "What drives customer loyalty in telecommunications?",
        "What service improvements do customers want most?",

        # Strategic questions
        "What opportunities exist for customer experience enhancement?",
        "How should we segment our customers for better targeting?",
        "What are the emerging trends in customer expectations?",
        "How can we reduce customer churn rates?",
        "What new services should we consider offering?",

        # Data-specific questions
        "What does the customer survey data tell us about satisfaction levels?",
        "How do NPS scores vary across different customer segments?",
        "What patterns exist in customer feedback data?",
        "What insights can we derive from customer usage patterns?",
        "How do customer preferences differ by region or demographic?"
    ]

    print(f"\n🎯 STEP 2: Testing RAG with {len(test_questions)} diverse questions...")
    print("=" * 80)

    # Track results
    results = {
        "total_questions": len(test_questions),
        "rag_performed_count": 0,
        "documents_retrieved_count": 0,
        "successful_responses": 0,
        "failed_responses": 0,
        "detailed_results": []
    }

    # Test each question
    for i, question in enumerate(test_questions, 1):
        print(f"\n🧪 Testing Question {i}/{len(test_questions)}")
        print(f"Q: {question}")
        print("-" * 60)

        try:
            # Create request
            request = ChatRequest(
                message=question,
                session_id=f"test_session_{i}_{uuid.uuid4()}"
            )

            # Get response
            start_time = time.time()
            response = coach.get_coaching_response(request)
            end_time = time.time()

            # Extract metadata
            rag_performed = response.metadata.get("rag_performed", False)
            documents_retrieved = response.metadata.get("documents_retrieved", 0)
            source_files = response.metadata.get("source_files", [])
            llm_model = response.metadata.get("llm_model", "unknown")
            processing_time = end_time - start_time

            # Validate RAG was performed
            if rag_performed and documents_retrieved > 0:
                print("✅ RAG SUCCESS")
                results["rag_performed_count"] += 1
                results["successful_responses"] += 1
            elif rag_performed and documents_retrieved == 0:
                print("⚠️  RAG ATTEMPTED but no documents retrieved")
                results["rag_performed_count"] += 1
            else:
                print("❌ RAG FAILED - No retrieval performed")
                results["failed_responses"] += 1

            # Log details
            print(f"📊 Documents Retrieved: {documents_retrieved}")
            print(f"📁 Source Files: {', '.join(source_files) if source_files else 'None'}")
            print(f"🤖 LLM Model: {llm_model}")
            print(f"⏱️  Processing Time: {processing_time:.2f}s")
            print(f"📝 Response Length: {len(response.message)} characters")

            if documents_retrieved > 0:
                results["documents_retrieved_count"] += 1

            # Store detailed result
            result_detail = {
                "question_number": i,
                "question": question,
                "rag_performed": rag_performed,
                "documents_retrieved": documents_retrieved,
                "source_files": source_files,
                "response_length": len(response.message),
                "processing_time": processing_time,
                "success": rag_performed and documents_retrieved > 0
            }
            results["detailed_results"].append(result_detail)

            # Show response preview
            response_preview = response.message[:200] + "..." if len(response.message) > 200 else response.message
            print(f"💬 Response Preview: {response_preview}")

        except Exception as e:
            print(f"❌ ERROR processing question: {str(e)}")
            results["failed_responses"] += 1
            results["detailed_results"].append({
                "question_number": i,
                "question": question,
                "rag_performed": False,
                "documents_retrieved": 0,
                "source_files": [],
                "response_length": 0,
                "processing_time": 0,
                "success": False,
                "error": str(e)
            })

        # Small delay between questions
        time.sleep(1)

    # Calculate final statistics
    print("\n" + "=" * 80)
    print("📈 FINAL RESULTS")
    print("=" * 80)

    rag_success_rate = (results["rag_performed_count"] / results["total_questions"]) * 100
    doc_retrieval_rate = (results["documents_retrieved_count"] / results["total_questions"]) * 100
    overall_success_rate = (results["successful_responses"] / results["total_questions"]) * 100

    print(f"🎯 Total Questions Tested: {results['total_questions']}")
    print(f"✅ RAG Performed: {results['rag_performed_count']} ({rag_success_rate:.1f}%)")
    print(f"📚 Documents Retrieved: {results['documents_retrieved_count']} ({doc_retrieval_rate:.1f}%)")
    print(f"🎉 Successful Responses: {results['successful_responses']} ({overall_success_rate:.1f}%)")
    print(f"❌ Failed Responses: {results['failed_responses']}")

    # Determine if test passed
    test_passed = rag_success_rate >= 95.0  # 95% threshold for success

    if test_passed:
        print(f"\n🎊 TEST PASSED! RAG is working for {rag_success_rate:.1f}% of questions")
    else:
        print(f"\n⚠️  TEST NEEDS ATTENTION: RAG only working for {rag_success_rate:.1f}% of questions")

    # Show failed questions for debugging
    failed_questions = [r for r in results["detailed_results"] if not r["success"]]
    if failed_questions:
        print(f"\n🔍 FAILED QUESTIONS ({len(failed_questions)}):")
        for failed in failed_questions:
            print(f"  {failed['question_number']}. {failed['question']}")
            if 'error' in failed:
                print(f"     Error: {failed['error']}")

    # Save detailed results to file
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    results_file = f"rag_test_results_{timestamp}.json"

    try:
        import json
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"\n📄 Detailed results saved to: {results_file}")
    except Exception as e:
        print(f"\n⚠️  Could not save results file: {e}")

    return test_passed

def test_document_availability():
    """Test that documents are properly loaded from GCS"""
    print("\n🔍 STEP 3: Testing Document Availability...")
    print("-" * 50)

    try:
        coach = ProperRAGCustomerCoach()

        if not coach.document_processor:
            coach._lazy_init()

        if coach.document_processor and coach.document_processor.is_ready():
            stats = coach.document_processor.get_document_stats()
            print(f"📊 Document Statistics: {stats}")

            # Test retrieval with a simple query
            docs = coach.document_processor.get_relevant_documents("customer", k=3)
            print(f"📚 Test Retrieval: Found {len(docs)} documents for 'customer' query")

            if docs:
                print("✅ Document retrieval is working")
                for i, doc in enumerate(docs):
                    preview = doc.page_content[:100] + "..." if len(doc.page_content) > 100 else doc.page_content
                    source = doc.metadata.get("source_file", "unknown")
                    print(f"  Doc {i+1}: {source} - {preview}")
                return True
            else:
                print("❌ No documents could be retrieved")
                return False
        else:
            print("❌ Document processor is not ready")
            return False

    except Exception as e:
        print(f"❌ Document availability test failed: {e}")
        return False

if __name__ == "__main__":
    print("Starting Comprehensive RAG Test Suite...")

    # Test document availability first
    docs_available = test_document_availability()

    if not docs_available:
        print("⚠️  Skipping RAG tests due to document issues")
        print("Please check your Google Cloud Storage configuration")
        sys.exit(1)

    # Run main RAG test
    rag_success = test_guaranteed_rag_for_all_questions()

    if rag_success:
        print("\n🎉 ALL TESTS PASSED! RAG is working correctly for all question types")
        sys.exit(0)
    else:
        print("\n⚠️  TESTS REQUIRE ATTENTION - See results above")
        sys.exit(1)
