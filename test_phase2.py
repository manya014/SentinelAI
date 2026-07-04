"""Phase 2 end-to-end tests for Knowledge Base & AI Analysis services."""

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


# ------------------------------------------------------------------
# Knowledge Base Tests
# ------------------------------------------------------------------


def test_index_stats_empty():
    """Stats endpoint should work even with an empty index."""
    response = client.get("/api/v1/knowledge/stats")
    assert response.status_code == 200
    data = response.json()
    assert "total_vectors" in data
    assert "embedding_model" in data
    print(f"  Index stats: {data}")


def test_ingest_sample_data():
    """Ingest sample_data/ directory and verify documents are indexed."""
    response = client.post("/api/v1/knowledge/ingest-sample-data")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["documents_processed"] > 0
    print(f"  Ingested {data['documents_processed']} document(s): {data['details']}")
    print(f"  Index stats: {data['index_stats']}")
    return data


def test_list_documents():
    """Verify that ingested documents appear in the list."""
    response = client.get("/api/v1/knowledge/documents")
    assert response.status_code == 200
    docs = response.json()
    assert len(docs) > 0
    for doc in docs:
        assert doc["status"] == "Complete"
    print(f"  Found {len(docs)} document(s)")


def test_search_knowledge():
    """Semantic search should return relevant chunks."""
    response = client.post(
        "/api/v1/knowledge/search",
        params={"query": "payment API 500 errors database connection", "top_k": 3},
    )
    assert response.status_code == 200
    results = response.json()
    assert len(results) > 0
    print(f"  Search returned {len(results)} result(s):")
    for r in results:
        print(f"    - {r['filename']} (score: {r['score']:.3f}): {r['chunk_text'][:80]}...")


def test_ingest_idempotent():
    """Re-ingesting should skip already-indexed documents."""
    response = client.post("/api/v1/knowledge/ingest-sample-data")
    assert response.status_code == 200
    data = response.json()
    for detail in data["details"]:
        assert detail["status"] == "skipped"
    print("  Re-ingestion correctly skipped existing documents.")


# ------------------------------------------------------------------
# AI Analysis Tests
# ------------------------------------------------------------------


def test_create_test_incident():
    """Create a test incident to use for AI analysis."""
    response = client.post(
        "/api/v1/incidents/",
        json={
            "title": "Payment API HTTP 500 - High Error Rate",
            "service": "Payment API",
            "severity": "SEV-1",
            "description": (
                "We are seeing a spike in HTTP 500 errors on the payment API. "
                "Customers are unable to complete checkout. Error rate jumped "
                "from 0.1% to 15% in the last 10 minutes. "
                "Recent deployment v1.8.2 was pushed 30 minutes ago."
            ),
        },
    )
    assert response.status_code == 201
    data = response.json()
    print(f"  Created test incident #{data['id']}: {data['title']}")
    return data["id"]


def test_analyze_incident(incident_id: int):
    """Run RAG analysis on the test incident."""
    response = client.post(
        f"/api/v1/ai/analyze/{incident_id}",
        json={"top_k": 3},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["incident_id"] == incident_id
    assert len(data["relevant_documents"]) > 0
    print(f"\n  === AI Analysis for Incident #{incident_id} ===")
    print(f"  Model: {data['model_used']}")
    print(f"  Confidence: {data['confidence']}")
    print(f"  Root Cause: {data['root_cause_hypothesis'][:200]}")
    print(f"  Remediation Steps:")
    for step in data["remediation_steps"]:
        print(f"    - {step}")
    print(f"  Relevant Docs: {[d['filename'] for d in data['relevant_documents']]}")
    return data


def test_analyze_nonexistent_incident():
    """Analyzing a non-existent incident should return 404."""
    response = client.post("/api/v1/ai/analyze/99999")
    assert response.status_code == 404
    print("  Correctly returned 404 for non-existent incident.")


def test_query_knowledge_base():
    """Freeform query against the knowledge base."""
    response = client.post(
        "/api/v1/ai/query",
        json={
            "question": "What should I check if the payment API has high 500 error rates?",
            "top_k": 3,
        },
    )
    assert response.status_code == 200
    data = response.json()
    print(f"\n  === Freeform Query ===")
    print(f"  Q: {data['question']}")
    print(f"  A: {data['answer'][:300]}")
    print(f"  Sources: {[d['filename'] for d in data['relevant_documents']]}")
    return data


# ------------------------------------------------------------------
# Runner
# ------------------------------------------------------------------


if __name__ == "__main__":
    print("\n=== Phase 2 Tests ===\n")

    print("1. Testing index stats (empty)...")
    test_index_stats_empty()

    print("\n2. Ingesting sample data...")
    test_ingest_sample_data()

    print("\n3. Listing documents...")
    test_list_documents()

    print("\n4. Searching knowledge base...")
    test_search_knowledge()

    print("\n5. Testing idempotent re-ingestion...")
    test_ingest_idempotent()

    print("\n6. Creating test incident...")
    incident_id = test_create_test_incident()

    print("\n7. Running AI analysis on incident...")
    test_analyze_incident(incident_id)

    print("\n8. Testing 404 for non-existent incident...")
    test_analyze_nonexistent_incident()

    print("\n9. Freeform knowledge base query...")
    test_query_knowledge_base()

    print("\n\nAll Phase 2 tests passed!")
