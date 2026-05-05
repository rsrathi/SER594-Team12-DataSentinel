# DataSentinel

DataSentinel is an AI-assisted data entry audit platform designed to identify data issues, generate SQL to validate data, and automate report creation for analyst and engineering roles. It reduces manual labor through computer automation, including schema alignment, conversational query completion, and consistent automated reporting — to improve confidence in audited data output.

### What's implemented

- **User authentication** — register, login, JWT-secured sessions
- **Dataset upload** — CSV and Excel files with automatic schema extraction
- **Conversational queries** — ask questions in plain English; Groq (Llama 3.3 70B) generates SQL, runs it, and returns a plain-language summary
- **Self-critique loop** — optional second-pass validation of generated SQL against the schema before execution; audit records whether a critique ran and the outcome
- **RAG context** — uploaded dataset schemas are embedded into ChromaDB to improve query accuracy
- **Chart visualisation** — charts auto-generated from query results
- **Documentation ingestion** — upload `.txt`/`.md`/`.rst` data dictionaries into the RAG store
- **Query audit log** — backend persistence and a UI to review past questions, SQL, summaries, status, and timestamps; export history as **Excel** or **PDF**

### Still to implement / roadmap

- **Expected-schema validation** — dedicated API to compare an uploaded dataset to a supplied “expected” schema and return explicit mismatch details for the user
- **Broader consistency reporting** — cross-dataset validation and scheduled audit workflows beyond the current query-and-export flow

**Repo:** https://github.com/sakshi-agx17/SER594-Team12-DataSentinel

## Team

| Name | GitHub |
|------|--------|
| Sakshi Agarwal | sakshi-agx17 |
| Bhavisha Sondagar | bsondaga |
| Disha Kempegowda | dkempego |
| Roshani Shriniwas Rathi | rsrathi |

---

## Architecture

The system architecture (components, data flow, and major integrations) is documented in **[`docs/Architecture Diagram.pdf`](docs/Architecture%20Diagram.pdf)**. Use that diagram as the canonical reference alongside the **Project Structure** section below.

---

## Services & Cost

| Service | Purpose |
|---------|---------|
| PostgreSQL 15 | User and dataset metadata |
| ChromaDB 0.5.3 | Vector store for RAG |
| Embeddings (local) | Default sentence-transformer via ChromaDB |
| Groq (Llama 3.3 70B) | Generates SQL from natural language queries |

> You need a **Groq API key** (free) from https://console.groq.com to use the `/datasets/query` endpoint. All other features work without it.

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

## Deployment notes

### Local (Docker Compose)

`docker-compose.yml` brings up **PostgreSQL**, **ChromaDB**, and the **FastAPI** backend. The React app is normally run with Vite on the host (`npm run dev`) for development.

- Use the root **`.env`** (from `.env.example`) so the backend resolves `DATABASE_URL`, `JWT_SECRET`, `GROQ_API_KEY`, `CHROMA_HOST`, and paths such as `UPLOAD_DIR` / `CHROMA_DB_DIR`.
- In Compose, **`CHROMA_HOST`** is set to `chromadb` automatically; **`DATABASE_URL`** in `.env.example` targets the `db` service hostname.
- Set **`FRONTEND_URL`** to the origin your browser uses (default in `.env.example` is `http://localhost:5173`) so CORS allows the SPA.

### Production-oriented checklist

- Set strong, unique **`JWT_SECRET`**; never commit real secrets.
- Point **`DATABASE_URL`** at a managed PostgreSQL instance and ensure migrations/tables match your deployment.
- Provide **`GROQ_API_KEY`** (and optional **`GROQ_MODEL`**) on the server for natural-language queries.
- Run ChromaDB as a reachable service (similar to Compose) or use embedded mode only if that matches your ops model.
- Build the frontend for static hosting (`cd frontend && npm run build`) and configure **`VITE_API_BASE_URL`** at build time so the SPA calls your public API URL (see `frontend/src/services/api.ts`).
- After a public deployment is live, add the **production URL** to this README (task owner: deployment lead).

---

## Demo Account

Use these credentials to log in at **http://localhost:5173**:

| Field | Value |
|-------|-------|
| Email | `test@example.com` |
| Password | `Test1234!` |

---

## Feature usage guide

### Web application

1. **Register or log in** — Create an account or use the demo account above.
2. **Dashboard** — Overview after sign-in.
3. **Upload Dataset** — Choose a CSV or Excel file; the app stores it, infers columns and types, and indexes the schema into Chroma for RAG.
4. **Ask Your Data** — Pick a dataset, type a question in natural language, and submit. The backend generates SQL (with self-critique when applicable), executes it, returns rows, a short summary, and optional charts.
5. **Audit Log** — Open **Audit Log** in the sidebar to see past queries, status, timestamps, SQL, and summaries. Use **Excel** or **PDF** to download an export of your history.
6. **Documentation (API)** — Upload auxiliary `.txt` / `.md` / `.rst` dictionary files via **`POST /docs/upload`** so retrieved context can include those chunks (see API Usage below).

### API highlights

All endpoints except `/auth/signup`, `/auth/login`, and `/health` require a `Bearer` token.

### Register

```bash
curl -X POST http://localhost:8000/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"mypassword","user_type":"normal"}'
```

### Login

```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"mypassword"}'
```

Save the `access_token` from the response and use it as `Bearer <token>` below.

### Upload a Dataset

```bash
curl -X POST http://localhost:8000/datasets/upload \
  -H "Authorization: Bearer <token>" \
  -F "file=@your_data.csv"
```

Returns the dataset `id` and inferred schema. Schema is embedded into ChromaDB automatically.

### Query in Natural Language *(requires Groq API key — free)*

```bash
curl -X POST http://localhost:8000/datasets/query \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"dataset_id": 1, "question": "What are the top 5 products by revenue?"}'
```

Returns: SQL query + plain-language summary + result rows.

### Audit log (list and export)

- **List:** `GET /audit-log` with `Authorization: Bearer <token>`.
- **Export:** `GET /audit-log/export?format=xlsx` or `GET /audit-log/export?format=pdf`.

### Upload Documentation into RAG

```bash
curl -X POST http://localhost:8000/docs/upload \
  -H "Authorization: Bearer <token>" \
  -F "file=@data_dictionary.md"
```

Supported: `.txt`, `.md`, `.rst` (max 5 MB). Chunks are embedded into ChromaDB for query context.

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

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | ✅ | — | PostgreSQL connection string |
| `JWT_SECRET` | ✅ | — | Secret for signing JWTs |
| `GROQ_API_KEY` | ⚠️ needed for queries | — | Free key from console.groq.com — needed for `/datasets/query` |
| `GROQ_MODEL` | ❌ | `llama-3.3-70b-versatile` | Groq model to use |
| `CHROMA_HOST` | ❌ | *(empty)* | ChromaDB host — blank = embedded mode |
| `CHROMA_PORT` | ❌ | `8000` | ChromaDB port (Docker internal port) |
| `CHROMA_DB_DIR` | ❌ | `/data/chroma` | Embedded ChromaDB storage path |
| `UPLOAD_DIR` | ❌ | `/data/uploads` | Uploaded file storage path |
| `FRONTEND_URL` | ❌ | `http://localhost:5173` | CORS allowed origin |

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
│   │   ├── services/      # ingestion, RAG, LLM, SQL execution, ChromaDB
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




