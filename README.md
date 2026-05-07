# DataSentinel

DataSentinel is an AI-assisted data quality audit platform that identifies data issues, generates SQL from natural language queries, detects anomalies in query results, and automates report creation for analyst and engineering roles. It reduces manual labor through computer automation, including schema alignment, conversational query completion, anomaly detection (duplicate rows, null ratios, and numeric outliers), and consistent automated reporting — to improve confidence in audited data output.

## Team

| Name | GitHub |
|------|--------|
| Sakshi Agarwal | sakshi-agx17 |
| Bhavisha Sondagar | bsondaga |
| Disha Kempegowda | dkempego |
| Roshani Shriniwas Rathi | rsrathi |

---

## Live Deployment

| Component | URL |
|-----------|-----|
| Frontend | https://ser-594-team12-data-sentinel.vercel.app |
| Backend API | https://datasentinel-backend.onrender.com |
| Swagger UI | https://datasentinel-backend.onrender.com/docs |

> **Note:** The backend is on Render's free tier and may take ~30–50 seconds to respond after a period of inactivity (cold start). The first request will be slow; subsequent ones are fast.

---

## Architecture

See [`docs/Architecture Diagram.pdf`](docs/Architecture%20Diagram.pdf) for the full system architecture including components, data flow, and AI pipeline.

---

## Services

| Service | Purpose |
|---------|---------|
| PostgreSQL 15 | User and dataset metadata |
| ChromaDB 0.5.3 | Vector store for RAG |
| Embeddings (local) | ONNX-based embeddings via ChromaDB DefaultEmbeddingFunction |
| Groq (Llama 3.3 70B) | Generates SQL from natural language queries |


> You need a **Groq API key** from https://console.groq.com to use the `/datasets/query` endpoint. All other features work without it.

---

## Quick Start

**Prerequisites:** Docker Desktop, Git, Node.js 18+

### 1. Clone and configure

```bash
git clone https://github.com/sakshi-agx17/SER594-Team12-DataSentinel.git
cd SER594-Team12-DataSentinel
cp .env.example .env
```

Edit `.env` — required values:

```
JWT_SECRET=<run: python -c "import secrets; print(secrets.token_hex(32))">
GROQ_API_KEY=<your free key from console.groq.com>
```

> If you edit `.env` after the containers are already running, restart the backend to apply changes:
> ```bash
> docker-compose restart backend
> ```

### 2. Start the backend (Docker)

```bash
docker-compose up --build
```

| Service | URL |
|---------|-----|
| API | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| ChromaDB | http://localhost:8001 |

### 3. Start the frontend (local)

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at **http://localhost:5173**

---

## Demo Account

Use these credentials to log in:

| Field | Value |
|-------|-------|
| Email | `test@example.com` |
| Password | `Test1234!` |

---

## Feature usage guide

| Step | Feature | What it does |
|------|---------|--------------|
| 1 | **Register / Log in** | Create an account or use the demo account above. |
| 2 | **Dashboard** | Overview after sign-in. |
| 3 | **Upload Dataset** | Choose a CSV or Excel file; the app stores it, infers columns and types, and indexes the schema into Chroma for RAG. |
| 4 | **Ask Your Data** | Pick a dataset, type a question in natural language, and submit. The backend generates SQL (with self-critique), executes it, and returns rows, a summary, and optional charts. |
| 4a | **Anomaly Detection** | After each query, the system automatically scans the returned rows for duplicate records, high null ratios, and numeric outliers (IQR fences). Exact flagged values and fence bounds are shown inline on the Query page. |
| 5 | **Audit Log** | Review past queries, status, timestamps, SQL, summaries, and anomaly signals per query. Export history as **Excel** or **PDF**. |
| 6 | **Documentation ingestion** | Upload `.txt` / `.md` / `.rst` data dictionaries via `POST /docs/upload` to improve RAG context. |

> Full API reference is available at `http://localhost:8000/docs` (Swagger UI).

---

## Running tests

Tests live under **`backend/tests/`** and use **pytest** with an isolated SQLite database (see `conftest.py`).

### Install and run locally

From the **`backend`** directory:

```bash
pip install -r requirements.txt
set DATABASE_URL=sqlite:///./ci_app.db
set JWT_SECRET=ci-placeholder-secret-min-64-hexchars-0123456789abcdef0123456789abcdef
set CHROMA_DB_DIR=%CD%\.chroma_local
set UPLOAD_DIR=%CD%\.uploads_local
set GROQ_API_KEY=
pytest tests/ -v --tb=short
```

On **macOS / Linux**, use `export` instead of `set` for the environment variables.

> `JWT_SECRET` must be sufficiently long for the application’s security settings; the value above mirrors the CI workflow.

### Continuous integration

GitHub Actions runs the same suite on every **push** and **pull request** (workflow: **`.github/workflows/ci.yml`**): Python 3.11, installs `backend/requirements.txt`, and runs `pytest tests/ -v --tb=short` with CI-safe env vars.

---

## Evaluation instructions

The **AI evaluation module** scores the query pipeline on quantitative metrics (**SQL correctness rate** and **Precision@K** for RAG context) with an optional **baseline** comparison (no RAG, fixed generation settings).

Detailed options and fixture format: **[`backend/eval/README.md`](backend/eval/README.md)**.

### Quick run

```bash
cd backend
python -m eval.run_eval --fixture eval/fixtures/sample_queries.json
```

Add **`--baseline`** to include the baseline comparison. Optional: **`--k N`** to set the top-K chunks for Precision@K (see `eval/run_eval.py`).

The script loads the repo **`.env`** for **`GROQ_API_KEY`** and related settings; ensure your key is set before running evaluations that call the live model.

---

## Environment Variables

See `.env.example` for the full list. Required values:

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL connection string |
| `JWT_SECRET` | Secret for signing JWTs |
| `GROQ_API_KEY` | Free key from console.groq.com — needed for `/datasets/query` |

Optional: `GROQ_MODEL` (default `llama-3.3-70b-versatile`), `CHROMA_HOST`, `CHROMA_PORT`, `CHROMA_DB_DIR`, `UPLOAD_DIR`, `FRONTEND_URL`.

---

## Project Structure

```
.
├── backend/
│   ├── app/
│   │   ├── core/          # config, JWT middleware, security helpers
│   │   ├── models/        # SQLAlchemy models (User, Dataset, AuditLog, …)
│   │   ├── routers/       # auth, datasets, docs, audit_log API endpoints
│   │   ├── schemas/       # Pydantic request/response schemas
│   │   ├── services/      # ingestion, RAG, LLM, SQL execution, ChromaDB, anomaly detection
│   │   ├── database.py
│   │   └── main.py
│   ├── eval/              # AI evaluation scripts (metrics + baseline)
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/              # React + Vite (auth, upload, query, audit log)
├── docs/
│   ├── Architecture Diagram.pdf
│   └── CONTRIBUTIONS.md
├── docker-compose.yml
└── .env.example
```
YouTube Video: https://youtu.be/HjwRgHFjcow