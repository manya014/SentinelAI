"""Phase 3 Benchmark: Compare FAISS, BM25, and Hybrid retrieval.

Measures Recall@k and ranking order for the same queries across all
three strategies using the sample data as ground truth.
"""

import time
import sys
import os

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

# ------------------------------------------------------------------
# Ground truth: queries and their expected relevant filenames
# ------------------------------------------------------------------

BENCHMARK_QUERIES = [
    {
        "query": "payment API HTTP 500 errors high error rate",
        "relevant": ["payment_api_500.md", "v1_8_2_payment_api.md"],
        "description": "Direct match -- both runbook and deployment notes are relevant",
    },
    {
        "query": "database connection pool exhaustion PostgreSQL",
        "relevant": ["payment_api_500.md"],
        "description": "Specific root cause mentioned in runbook",
    },
    {
        "query": "Stripe integration checkout sessions API",
        "relevant": ["v1_8_2_payment_api.md"],
        "description": "Deployment-specific change",
    },
    {
        "query": "rate limiting 429 Too Many Requests",
        "relevant": ["v1_8_2_payment_api.md"],
        "description": "Known issue in deployment notes",
    },
    {
        "query": "rollback deployment bug environment variable",
        "relevant": ["payment_api_500.md", "v1_8_2_payment_api.md"],
        "description": "Mitigation step + deployment context",
    },
    {
        "query": "DB_POOL_SIZE configuration increase",
        "relevant": ["payment_api_500.md", "v1_8_2_payment_api.md"],
        "description": "Config mentioned in both docs",
    },
]

K_VALUES = [1, 3, 5]
STRATEGIES = ["semantic", "keyword", "hybrid"]


# ------------------------------------------------------------------
# Setup: ensure data is ingested
# ------------------------------------------------------------------


def setup():
    """Ingest sample data if not already done."""
    # Clear existing index for clean benchmark
    from knowledge_base_service.embedding_service import embedding_service
    from core.database import SessionLocal
    from knowledge_base_service.models import KnowledgeDocument

    embedding_service.clear_index()
    
    # Also clear DB records so they aren't skipped during ingestion
    db = SessionLocal()
    try:
        db.query(KnowledgeDocument).delete()
        db.commit()
    finally:
        db.close()

    # Re-ingest
    response = client.post("/api/v1/knowledge/ingest-sample-data")
    assert response.status_code == 200
    data = response.json()
    print(f"Setup: Ingested {data['documents_processed']} documents")
    print(f"  Index: {data['index_stats']}")
    return data


# ------------------------------------------------------------------
# Benchmark runner
# ------------------------------------------------------------------


def compute_recall_at_k(retrieved_filenames, relevant_filenames, k):
    """Compute Recall@k: fraction of relevant docs found in top-k results."""
    top_k = retrieved_filenames[:k]
    hits = len(set(top_k) & set(relevant_filenames))
    return hits / len(relevant_filenames) if relevant_filenames else 0.0


def run_benchmark():
    """Run all queries through all strategies and collect metrics."""
    results = {}

    for strategy in STRATEGIES:
        results[strategy] = {
            "queries": [],
            "recall_at_k": {k: [] for k in K_VALUES},
            "latencies_ms": [],
        }

        for q in BENCHMARK_QUERIES:
            start = time.perf_counter()
            response = client.post(
                "/api/v1/retrieval/search",
                json={
                    "query": q["query"],
                    "strategy": strategy,
                    "top_k": max(K_VALUES),
                },
            )
            elapsed_ms = (time.perf_counter() - start) * 1000

            assert response.status_code == 200, (
                f"Strategy {strategy} failed: {response.text}"
            )
            data = response.json()

            retrieved_filenames = [r["filename"] for r in data]
            retrieved_scores = [
                (r["filename"], r.get("final_score", 0.0)) for r in data
            ]

            # Compute recall at each k
            for k in K_VALUES:
                recall = compute_recall_at_k(
                    retrieved_filenames, q["relevant"], k
                )
                results[strategy]["recall_at_k"][k].append(recall)

            results[strategy]["queries"].append(
                {
                    "query": q["query"][:50],
                    "description": q["description"],
                    "relevant": q["relevant"],
                    "retrieved": retrieved_filenames,
                    "scores": retrieved_scores,
                }
            )
            results[strategy]["latencies_ms"].append(elapsed_ms)

    return results


# ------------------------------------------------------------------
# Reporting
# ------------------------------------------------------------------


def print_separator(char="-", width=90):
    print(char * width)


def print_report(results):
    """Print formatted benchmark results."""
    print("\n")
    print_separator("=")
    print("  RETRIEVAL BENCHMARK RESULTS")
    print_separator("=")

    # --- Per-query ranking comparison ---
    print("\n1. RANKING ORDER COMPARISON")
    print_separator()

    for i, q in enumerate(BENCHMARK_QUERIES):
        print(f"\n  Query {i + 1}: \"{q['query'][:60]}\"")
        print(f"  Ground truth: {q['relevant']}")
        print()

        for strategy in STRATEGIES:
            sq = results[strategy]["queries"][i]
            scores_str = ", ".join(
                f"{fn} ({sc:.4f})" for fn, sc in sq["scores"][:3]
            )
            print(f"    [{strategy:>8}] {scores_str}")

    # --- Recall@k summary ---
    print("\n")
    print_separator()
    print("2. RECALL@K SUMMARY")
    print_separator()

    header = f"  {'Strategy':>10}"
    for k in K_VALUES:
        header += f"  {'Recall@' + str(k):>10}"
    header += f"  {'Avg Latency':>12}"
    print(header)
    print_separator()

    for strategy in STRATEGIES:
        row = f"  {strategy:>10}"
        for k in K_VALUES:
            recalls = results[strategy]["recall_at_k"][k]
            avg_recall = sum(recalls) / len(recalls) if recalls else 0.0
            row += f"  {avg_recall:>10.3f}"
        avg_latency = (
            sum(results[strategy]["latencies_ms"])
            / len(results[strategy]["latencies_ms"])
        )
        row += f"  {avg_latency:>9.1f}ms"
        print(row)

    print_separator()

    # --- Per-query recall detail ---
    print("\n3. PER-QUERY RECALL@3 DETAIL")
    print_separator()

    header = f"  {'Query':>50}"
    for strategy in STRATEGIES:
        header += f"  {strategy:>10}"
    print(header)
    print_separator()

    for i, q in enumerate(BENCHMARK_QUERIES):
        row = f"  {q['query'][:50]:>50}"
        for strategy in STRATEGIES:
            recall = results[strategy]["recall_at_k"][3][i]
            row += f"  {recall:>10.3f}"
        print(row)

    print_separator()

    # --- Strategy verdict ---
    print("\n4. VERDICT")
    print_separator()

    best_strategy = None
    best_avg_recall = -1
    for strategy in STRATEGIES:
        recalls = results[strategy]["recall_at_k"][3]
        avg = sum(recalls) / len(recalls) if recalls else 0
        if avg > best_avg_recall:
            best_avg_recall = avg
            best_strategy = strategy

    print(f"  Best strategy by Recall@3: {best_strategy} ({best_avg_recall:.3f})")
    print()


# ------------------------------------------------------------------
# Test endpoints
# ------------------------------------------------------------------


def test_retrieval_stats():
    """Verify the stats endpoint works after benchmark queries."""
    response = client.get("/api/v1/retrieval/stats")
    assert response.status_code == 200
    data = response.json()
    assert data["total_queries"] > 0
    print(f"Stats: {data}")


def test_retrieval_debug():
    """Verify the debug endpoint captures recent queries."""
    response = client.get("/api/v1/retrieval/debug")
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0
    last = data[-1]
    assert "query" in last
    assert "per_strategy_rankings" in last
    print(f"Debug: {len(data)} entries, last query: '{last['query'][:40]}'")


def test_retrieval_debug_last():
    """Verify the debug/last endpoint."""
    response = client.get("/api/v1/retrieval/debug/last")
    assert response.status_code == 200
    data = response.json()
    assert data is not None
    assert "strategy_used" in data
    print(f"Debug/last: strategy={data['strategy_used']}, latency={data['total_latency_ms']:.1f}ms")


def test_metadata_filter():
    """Test metadata filtering."""
    response = client.post(
        "/api/v1/retrieval/search",
        json={
            "query": "payment API errors",
            "strategy": "hybrid",
            "top_k": 5,
            "filters": {"source": "runbooks"},
        },
    )
    assert response.status_code == 200
    data = response.json()
    # All results should be from runbooks
    for r in data:
        assert "runbook" in (r.get("section") or "").lower() or "runbook" in r["filename"].lower() or "payment_api_500" in r["filename"].lower(), (
            f"Expected runbook source, got: {r['filename']} section={r.get('section')}"
        )
    print(f"Filter test: {len(data)} results (filtered to runbooks)")


# ------------------------------------------------------------------
# Main
# ------------------------------------------------------------------


if __name__ == "__main__":
    print("\n=== Phase 3: Retrieval Benchmark ===\n")

    print("Setting up...")
    setup()

    print("\nRunning benchmark...")
    results = run_benchmark()
    print_report(results)

    print("\nTesting endpoints...")
    test_retrieval_stats()
    test_retrieval_debug()
    test_retrieval_debug_last()
    test_metadata_filter()

    print("\nAll Phase 3 benchmarks and tests passed!")
