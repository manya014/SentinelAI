# Phase 2 Walkthrough: Knowledge Base & RAG Pipeline

## Summary

Phase 2 adds the intelligence layer to SentinelAI — a **Knowledge Base service** for document ingestion and semantic search, and an **AI Analysis service** that uses RAG (Retrieval-Augmented Generation) to automatically analyze incidents.

---

## What Was Built

### Knowledge Base Service
| File | Purpose |
|------|---------|
| [embedding_service.py](file:///c:/Users/manya/Documents/githubprojects/SentinelAI/knowledge_base_service/embedding_service.py) | FAISS vector store — chunks documents, generates embeddings with `BAAI/bge-small-en-v1.5`, persists index to disk, runs cosine-similarity search |
| [service.py](file:///c:/Users/manya/Documents/githubprojects/SentinelAI/knowledge_base_service/service.py) | Business logic — file upload, sample data ingestion, semantic search orchestration |
| [routes.py](file:///c:/Users/manya/Documents/githubprojects/SentinelAI/knowledge_base_service/routes.py) | REST API — upload, list documents, search, ingest sample data, index stats |

### AI Analysis Service
| File | Purpose |
|------|---------|
| [llm_client.py](file:///c:/Users/manya/Documents/githubprojects/SentinelAI/ai_service/llm_client.py) | Groq LLM client with SRE-tuned system prompts; gracefully handles missing API key |
| [analysis_service.py](file:///c:/Users/manya/Documents/githubprojects/SentinelAI/ai_service/analysis_service.py) | RAG orchestrator — fetches incident → searches knowledge base → builds prompt → calls LLM → parses structured response |
| [schemas.py](file:///c:/Users/manya/Documents/githubprojects/SentinelAI/ai_service/schemas.py) | Pydantic models for analysis requests/responses |
| [routes.py](file:///c:/Users/manya/Documents/githubprojects/SentinelAI/ai_service/routes.py) | REST API — incident analysis and freeform knowledge queries |

### Modified Files
| File | Changes |
|------|---------|
| [main.py](file:///c:/Users/manya/Documents/githubprojects/SentinelAI/main.py) | Registered knowledge base and AI analysis routers |
| [config.py](file:///c:/Users/manya/Documents/githubprojects/SentinelAI/core/config.py) | Added `GROQ_MODEL_NAME`, chunking/search settings, bumped version to 0.2.0 |
| [requirements.txt](file:///c:/Users/manya/Documents/githubprojects/SentinelAI/requirements.txt) | Added 7 new dependencies (sentence-transformers, faiss-cpu, langchain ecosystem, etc.) |

---

## New API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/knowledge/upload` | Upload a markdown/text file for indexing |
| `GET` | `/api/v1/knowledge/documents` | List all indexed documents |
| `POST` | `/api/v1/knowledge/search` | Semantic search across the knowledge base |
| `POST` | `/api/v1/knowledge/ingest-sample-data` | Bulk-ingest sample_data/ directory |
| `GET` | `/api/v1/knowledge/stats` | FAISS index statistics |
| `POST` | `/api/v1/ai/analyze/{incident_id}` | RAG-powered incident analysis |
| `POST` | `/api/v1/ai/query` | Freeform question against the knowledge base |

---

## Test Results

All 9 tests passed:

| # | Test | Result |
|---|------|--------|
| 1 | Index stats (empty) | PASS |
| 2 | Ingest sample data | PASS — 2 docs, 6 chunks indexed |
| 3 | List documents | PASS — 2 docs, both status "Complete" |
| 4 | Semantic search | PASS — top result scored 0.793 relevance |
| 5 | Idempotent re-ingestion | PASS — correctly skipped existing docs |
| 6 | Create test incident | PASS |
| 7 | AI analysis (no API key) | PASS — graceful degradation |
| 8 | Non-existent incident | PASS — returned 404 |
| 9 | Freeform query (no API key) | PASS — graceful degradation |

> [!NOTE]
> Tests 7 and 9 show graceful degradation because `GROQ_API_KEY` is not configured. The RAG retrieval still works — relevant documents are correctly identified. Once you add a valid Groq API key, the LLM will generate full root-cause analysis and remediation steps.

---

## Next Steps

To enable full AI-powered analysis, update your `.env` file:
```
GROQ_API_KEY=your-actual-groq-api-key
```

Then test the full pipeline:
```bash
uvicorn main:app --reload
# 1. Ingest sample data: POST /api/v1/knowledge/ingest-sample-data
# 2. Create an incident: POST /api/v1/incidents/
# 3. Analyze it: POST /api/v1/ai/analyze/{incident_id}
```
