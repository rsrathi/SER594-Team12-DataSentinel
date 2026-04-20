# DataSentinel

AI-powered data quality platform — upload CSV/Excel datasets, ask questions in plain English, get SQL + answers back.

**Repo:** https://github.com/sakshi-agx17/SER594-Team12-DataSentinel

## Team

| Name | GitHub |
|------|--------|
| Sakshi Agarwal | sakshi-agx17 |
| Bhavisha Sondagar | bsondaga |
| Disha Kempegowda | dkempego |
| Roshani Shriniwas Rathi | rsrathi |

---

## Services & Cost

| Service | Cost | Purpose |
|---------|------|---------|
| PostgreSQL 15 | Free | User and dataset metadata |
| ChromaDB 0.5.3 | Free | Vector store for RAG |
| Embeddings (local) | Free | Default sentence-transformer via ChromaDB |
| **Anthropic Claude** | **Paid** | Generates SQL from natural language queries |

> You need an **Anthropic API key** from https://console.anthropic.com to use the `/datasets/query` endpoint. All other features work without it.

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
ANTHROPIC_API_KEY=<your key from console.anthropic.com>
```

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

## API Usage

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

### Query in Natural Language *(requires Anthropic key)*

```bash
curl -X POST http://localhost:8000/datasets/query \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"dataset_id": 1, "question": "What are the top 5 products by revenue?"}'
```

Returns: SQL query + plain-language summary + result rows.

### Upload Documentation into RAG

```bash
curl -X POST http://localhost:8000/docs/upload \
  -H "Authorization: Bearer <token>" \
  -F "file=@data_dictionary.md"
```

Supported: `.txt`, `.md`, `.rst` (max 5 MB). Chunks are embedded into ChromaDB for query context.

---

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | ✅ | — | PostgreSQL connection string |
| `JWT_SECRET` | ✅ | — | Secret for signing JWTs |
| `ANTHROPIC_API_KEY` | ⚠️ paid | — | Anthropic key — needed for `/datasets/query` |
| `ANTHROPIC_MODEL` | ❌ | `claude-3-5-sonnet-20241022` | Claude model to use |
| `CHROMA_HOST` | ❌ | *(empty)* | ChromaDB host — blank = embedded mode |
| `CHROMA_PORT` | ❌ | `8000` | ChromaDB port (Docker internal port) |
| `CHROMA_DB_DIR` | ❌ | `/data/chroma` | Embedded ChromaDB storage path |
| `UPLOAD_DIR` | ❌ | `/data/uploads` | Uploaded file storage path |
| `FRONTEND_URL` | ❌ | `http://localhost:3000` | CORS allowed origin |

---

## Project Structure

```
.
├── backend/
│   ├── app/
│   │   ├── core/          # config, JWT middleware, security helpers
│   │   ├── models/        # SQLAlchemy models (User, Dataset)
│   │   ├── routers/       # auth, datasets, docs API endpoints
│   │   ├── schemas/       # Pydantic request/response schemas
│   │   ├── services/      # ingestion, RAG, LLM, SQL execution, ChromaDB
│   │   ├── database.py
│   │   └── main.py
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/              # React + Vite (register, login, upload, query pages)
├── docs/
├── docker-compose.yml
└── .env.example
```

# DataSentinel

DataSentinel is an AI-powered data quality intelligence platform. Upload a CSV or Excel file, ask questions in plain English, and get back SQL queries, plain-language summaries, and result rows — powered by RAG + Claude.

## Repository
https://github.com/sakshi-agx17/SER594-Team12-DataSentinel

## Team
| Name | GitHub username |
| ---- | --------------- |
| Sakshi Agarwal | sakshi-agx17 |
| Bhavisha Sondagar | bsondaga |
| Disha Kempegowda | dkempego |
| Roshani Shriniwas Rathi | rsrathi |

---

## Prerequisites

| Tool | Version |
| ---- | ------- |
| Docker + Docker Compose | latest |
| Python | 3.11+ |
| Node.js | 18+ |
| Git | any |

---

## Dev Environment Setup

```bash
git clone https://github.com/sakshi-agx17/SER594-Team12-DataSentinel.git
cd SER594-Team12-DataSentinel
cp .env.example .env
# Edit .env and fill in your values (see Environment Variables below)
docker-compose up --build
```

The API is available at `http://localhost:8000`.  
Interactive API docs: `http://localhost:8000/docs`

> **Note:** The frontend is not yet implemented. All interactions below use `curl` against the REST API.

---

## Environment Variables

Copy `.env.example` to `.env` and set the following:

| Variable | Description |
| -------- | ----------- |
| `DATABASE_URL` | PostgreSQL connection string (default works with docker-compose) |
| `JWT_SECRET` | Random secret for signing JWTs — run `python -c "import secrets; print(secrets.token_hex(32))"` |
| `ANTHROPIC_API_KEY` | Your Anthropic API key from https://console.anthropic.com |
| `ANTHROPIC_MODEL` | Claude model to use (default: `claude-3-5-sonnet-20241022`) |
| `CHROMA_DB_DIR` | Path inside the container for ChromaDB storage (default: `/data/chroma`) |
| `UPLOAD_DIR` | Path inside the container for uploaded files (default: `/data/uploads`) |
| `FRONTEND_URL` | Frontend origin for CORS (default: `http://localhost:3000`) |

---

## Auth: Register & Login

### 1. Register a new account

```bash
curl -s -X POST http://localhost:8000/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"email": "you@example.com", "password": "yourpassword"}' | jq
```

### 2. Log in and get a token

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "you@example.com", "password": "yourpassword"}' \
  | jq -r '.access_token')

echo $TOKEN
```

Use `$TOKEN` in all subsequent requests via `-H "Authorization: Bearer $TOKEN"`.

---

## AI Technique #1 — RAG-Powered Natural Language Queries

### Step 1: Upload a dataset

```bash
curl -s -X POST http://localhost:8000/datasets/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@/path/to/your/data.csv" | jq
```

Note the `id` field in the response — this is your `dataset_id`.

### Step 2: Ask a natural language question

```bash
curl -s -X POST http://localhost:8000/datasets/query \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "dataset_id": 1,
    "question": "What are the top 5 products by total revenue?"
  }' | jq
```

**Response fields:**

| Field | Description |
| ----- | ----------- |
| `sql` | The SQL query generated by the LLM |
| `summary` | Plain-English explanation of the result |
| `rows` | Up to 100 result rows from the dataset |

### Step 3: List your uploaded datasets

```bash
curl -s http://localhost:8000/datasets \
  -H "Authorization: Bearer $TOKEN" | jq
```

---

## Project Structure

| Path | Purpose |
| ---- | ------- |
| `backend/` | FastAPI backend, AI services, database models |
| `backend/app/services/ingestion.py` | File parsing and schema extraction |
| `backend/app/services/rag.py` | ChromaDB indexing and retrieval |
| `backend/app/services/llm.py` | Anthropic Claude prompt builder and caller |
| `backend/app/services/sql_runner.py` | DuckDB SQL execution against uploaded data |
| `backend/app/routers/` | API route handlers |
| `docs/` | Project specification and diagrams |
| `.env.example` | Template for required environment variables |

---

## Deployment

Not yet hosted. Run locally with `docker-compose up --build`.