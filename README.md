# Sentinel AI

An Enterprise-grade Autonomous Incident Investigation Platform built with a Python (FastAPI) Backend and React (Vite) Frontend. 

Sentinel AI transforms the traditional RAG (Retrieval-Augmented Generation) paradigm into a fully automated, agentic investigation workflow that diagnoses production incidents, builds timelines, finds root causes, and generates mitigation reports autonomously.

## 🚀 Features

- **Autonomous Investigation Engine**: Multi-stage pipeline simulating an SRE's thought process.
- **Hybrid Retrieval System**: Combines FAISS (Semantic) and BM25 (Keyword) search with Reciprocal Rank Fusion.
- **Automated Root Cause Analysis (RCA)**: Powered by Groq (LLaMA 3.1).
- **Timeline Reconstruction**: Zero-hallucination timeline extraction via Regex and metadata.
- **Explainable Confidence Scoring**: Evaluates investigation quality based on retrieval hit-rates and evidence agreement.
- **Enterprise Dashboard**: Real-time polling, animated workflows, circular gauges, and comprehensive metrics.

---

## 🏗 System Architecture

The application is fully decoupled, following SOLID principles. The Orchestrator manages state transitions, while independent stages handle specific business logic.

```mermaid
graph TD
    UI[React Frontend] -->|REST API| API[FastAPI Backend]
    
    subgraph Backend
        API --> IM[Incident Service]
        API --> IE[Investigation Engine]
        API --> KB[Knowledge Base Service]
        
        IE -->|1. Collects Evidence| RS[Retrieval Service]
        RS --> FAISS[(FAISS Index)]
        RS --> BM25[(BM25 Index)]
        
        IE -->|2. Extracts Timeline| TR[Timeline Reconstructor]
        IE -->|3. Analyzes Root Cause| RCA[Root Cause Analyzer]
        IE -->|4. Generates Fixes| RG[Recommendation Gen]
        IE -->|5. Evaluates| CE[Confidence Evaluator]
        IE -->|6. Formats| Rep[Report Generator]
        
        RCA -.-> LLM[Groq LLM API]
        RG -.-> LLM
    end
    
    IE -.->|Saves State| DB[(SQLite DB)]
```

### Investigation Pipeline

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> COLLECTING_EVIDENCE
    COLLECTING_EVIDENCE --> BUILDING_TIMELINE
    BUILDING_TIMELINE --> ANALYZING_ROOT_CAUSE
    ANALYZING_ROOT_CAUSE --> GENERATING_RECOMMENDATIONS
    GENERATING_RECOMMENDATIONS --> EVALUATING_CONFIDENCE
    EVALUATING_CONFIDENCE --> GENERATING_REPORT
    GENERATING_REPORT --> COMPLETED
    GENERATING_REPORT --> FAILED
```

---

## 📂 Folder Structure

```text
SentinelAI/
├── frontend/                   # React + Vite Application
│   ├── src/
│   │   ├── components/         # Reusable UI (Cards, Badges, Layout)
│   │   ├── pages/              # Dashboard, Investigations, Incidents
│   │   ├── lib/                # Tailwind utilities
│   │   └── api.ts              # Axios instance
│   ├── tailwind.config.js
│   └── package.json
│
├── core/                       # Backend config and Database
├── incident_service/           # Incident Management CRUD
├── investigation_engine/       # Autonomous Orchestration & Stages
├── knowledge_base_service/     # Ingestion & Chunking (Markdown)
├── retrieval_service/          # FAISS + BM25 Hybrid Retrieval
├── main.py                     # FastAPI entry point
└── requirements.txt            # Python dependencies
```

---

## 🛠 Tech Stack

### Frontend
- **Framework**: React 18 (Vite + TypeScript)
- **Styling**: Tailwind CSS + `lucide-react`
- **Data Management**: React Query, Axios
- **Animations**: Framer Motion
- **Charts**: Recharts
- **Routing**: React Router DOM v6

### Backend
- **Framework**: FastAPI (Python 3.10+)
- **Database**: SQLite (SQLAlchemy ORM)
- **AI/LLM**: Groq (`llama-3.1-8b-instant`)
- **Vector DB**: FAISS + BAAI/bge-small-en-v1.5
- **Keyword Search**: rank-bm25

---

## 📡 API Overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/investigations/{id}/start` | Triggers a background investigation task. |
| `GET`  | `/api/v1/investigations/{id}` | Polls the real-time status and partial results. |
| `GET`  | `/api/v1/incidents` | Retrieves all incidents. |
| `POST` | `/api/v1/knowledge/ingest` | Uploads runbooks to FAISS/BM25. |

---

## 🚀 Deployment Guide

The application is designed to be deployed separately (Frontend to Edge, Backend to a standard PaaS).

### 1. Deploy Frontend (Vercel)
1. Push the repository to GitHub.
2. Import the project into Vercel.
3. Set the **Root Directory** to `frontend`.
4. Ensure the **Build Command** is `npm run build` and **Output Directory** is `dist`.
5. Add an Environment Variable: `VITE_API_URL=https://your-backend.onrender.com/api/v1`.
6. Deploy.

### 2. Deploy Backend (Render)
1. Import the repository into Render as a **Web Service**.
2. Set the **Build Command**: `pip install -r requirements.txt`.
3. Set the **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`.
4. Add Environment Variables:
   - `GROQ_API_KEY`: Your Groq token.
5. Deploy.

---

## 🔮 Future Improvements

1. **Async Task Queues**: Replace FastAPI `BackgroundTasks` with **Celery + Redis** for distributed, highly-scalable investigation workers.
2. **GraphRAG**: Integrate a Knowledge Graph strategy into the `retrieval_service` to map microservice dependencies natively.
3. **Log Aggregation Hook**: Automatically ingest raw logs from Datadog/Splunk into the evidence context window dynamically.
4. **Export to PDF**: Add a `pdfkit` module to the Report Generator stage for downloadable executive summaries.
