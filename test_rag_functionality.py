#!/usr/bin/env python3
"""
Test script to verify RAG functionality with Google Cloud Platform documents
"""

import sys
import os
import logging

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from backend.app.services.simplified_customer_coach import ProperRAGCustomerCoach
from backend.app.models.schemas import ChatRequest

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_rag_initialization():
    """Test RAG system initialization"""
    print("=" * 60)
    print("TESTING RAG SYSTEM INITIALIZATION")
    print("=" * 60)

    try:
        coach = ProperRAGCustomerCoach()
        print("✓ RAG Coach instance created successfully")

        # Test lazy initialization
        coach._lazy_init()
        print("✓ RAG system lazy initialization completed")

        # Get system status
        status = coach.get_system_status()
        print("\n📊 SYSTEM STATUS:")
        for key, value in status.items():
            print(f"  {key}: {value}")

        return coach, status

    except Exception as e:
        print(f"❌ RAG initialization failed: {e}")
        return None, None

def test_document_processor(coach):
    """Test document processor functionality"""
    print("\n" + "=" * 60)
    print("TESTING DOCUMENT PROCESSOR")
    print("=" * 60)

    if not coach or not coach.document_processor:
        print("❌ Document processor not available")
        return False

    try:
        # Check if documents are loaded
        doc_status = coach.document_processor.get_status()
        print("\n📋 DOCUMENT PROCESSOR STATUS:")
        for key, value in doc_status.items():
            print(f"  {key}: {value}")

        # Test document retrieval
        test_queries = [
            "customer satisfaction",
            "pricing strategy",
            "NPS score",
            "customer segments"
        ]

        print("\n🔍 TESTING DOCUMENT RETRIEVAL:")
        for query in test_queries:
            docs = coach.document_processor.get_relevant_documents(query, k=2)
            print(f"  Query: '{query}' -> Found {len(docs)} documents")
            if docs:
                print(f"    Sample content: {docs[0].page_content[:100]}...")

        return len([coach.document_processor.get_relevant_documents(q, k=1) for q in test_queries if coach.document_processor.get_relevant_documents(q, k=1)]) > 0

    except Exception as e:
        print(f"❌ Document processor test failed: {e}")
        return False

def test_gcs_connection(coach):
    """Test Google Cloud Storage connection"""
    print("\n" + "=" * 60)
    print("TESTING GOOGLE CLOUD STORAGE CONNECTION")
    print("=" * 60)

    if not coach or not coach.document_processor:
        print("❌ Document processor not available for GCS test")
        return False

    try:
        # Test GCS bucket access
        bucket = coach.document_processor.bucket
        print(f"✓ Connected to GCS bucket: {bucket.name}")

        # List files in bucket
        blobs = list(bucket.list_blobs())
        pdf_files = [blob.name for blob in blobs if blob.name.lower().endswith('.pdf')]

        print(f"📁 Bucket contents:")
        print(f"  Total files: {len(blobs)}")
        print(f"  PDF files: {len(pdf_files)}")
        print(f"  Sample PDFs: {pdf_files[:3]}")

        return len(pdf_files) > 0

    except Exception as e:
        print(f"❌ GCS connection test failed: {e}")
        return False

def test_rag_query(coach):
    """Test end-to-end RAG query functionality"""
    print("\n" + "=" * 60)
    print("TESTING END-TO-END RAG QUERIES")
    print("=" * 60)

    if not coach:
        print("❌ RAG coach not available")
        return False

    test_questions = [
        "What are the key customer satisfaction metrics?",
        "How can we improve customer retention?",
        "What pricing strategies work best?",
        "What are the main customer segments?"
    ]

    success_count = 0

    for question in test_questions:
        try:
            print(f"\n🤔 Question: {question}")

            request = ChatRequest(message=question, session_id="test-session")
            response = coach.get_coaching_response(request)

            print(f"✓ Response generated (confidence: {response.confidence_score})")
            print(f"  Sources found: {len(response.sources)}")
            print(f"  Response preview: {response.response[:200]}...")

            success_count += 1

        except Exception as e:
            print(f"❌ Query failed: {e}")

    print(f"\n📈 RESULTS: {success_count}/{len(test_questions)} queries successful")
    return success_count > 0

def main():
    """Run all RAG functionality tests"""
    print("🚀 STARTING RAG FUNCTIONALITY TESTS")
    print("This will test the intelligent RAG system with Google Cloud Platform documents\n")

    # Test 1: Initialize RAG system
    coach, status = test_rag_initialization()

    # Test 2: Document processor
    doc_test_passed = test_document_processor(coach)

    # Test 3: GCS connection
    gcs_test_passed = test_gcs_connection(coach)

    # Test 4: End-to-end RAG queries
    query_test_passed = test_rag_query(coach)

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    tests = [
        ("RAG Initialization", coach is not None),
        ("Document Processor", doc_test_passed),
        ("GCS Connection", gcs_test_passed),
        ("RAG Queries", query_test_passed)
    ]

    passed = sum(1 for _, result in tests if result)
    total = len(tests)

    for test_name, result in tests:
        status_icon = "✅" if result else "❌"
        print(f"{status_icon} {test_name}")

    print(f"\n🎯 OVERALL RESULT: {passed}/{total} tests passed")

    if passed == total:
        print("🎉 RAG system is fully functional with Google Cloud Platform integration!")
    elif passed >= 2:
        print("⚠️  RAG system is partially functional - some features may need attention")
    else:
        print("🚨 RAG system needs significant fixes before it can work properly")

    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
