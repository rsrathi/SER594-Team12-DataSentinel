# DataSentinel

DataSentinel is an AI-powered data quality intelligence platform. It helps analysts and data engineers find data issues, audit data pipelines, and ask questions about datasets in plain English.

## Project

DataSentinel accepts data uploads and documentation. It uses AI to generate SQL, check data quality, and build audit reports. The system keeps that work in a history log for each user.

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

## Quick Start (Docker)

### 1. Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (includes Docker Compose)
- Git

### 2. Clone and configure

```bash
git clone https://github.com/sakshi-agx17/SER594-Team12-DataSentinel.git
cd SER594-Team12-DataSentinel
cp .env.example .env
```

Open `.env` and fill in **at minimum**:

| Variable | Description |
|---|---|
| `JWT_SECRET` | Random hex string — run `python -c "import secrets; print(secrets.token_hex(32))"` |
| `OPENAI_API_KEY` | OpenAI key for embeddings (optional — falls back to local model if blank) |

### 3. Build and run

```bash
docker-compose up --build
```

Services started:
| Service | URL |
|---|---|
| FastAPI backend | http://localhost:8000 |
| Swagger UI (API docs) | http://localhost:8000/docs |
| PostgreSQL | localhost:5432 |
| ChromaDB | localhost:8001 |

---

## Local Development (no Docker)

### Prerequisites

- Python 3.11+
- PostgreSQL 15+ running locally
- Node.js 18+ (for frontend, when added)

### Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` in the project root (same as above), then set:

```
DATABASE_URL=postgresql://postgres:<password>@localhost:5432/datasentinel
CHROMA_DB_DIR=./chroma_data
UPLOAD_DIR=./uploads
```

### Run

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## API Usage

### Authentication

#### 1. Register

```bash
curl -X POST http://localhost:8000/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"mypassword","user_type":"normal"}'
```

Response: `{"access_token": "<jwt>", "token_type": "bearer"}`

#### 2. Login

```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"mypassword"}'
```

Save the `access_token` for all subsequent requests.

---

### Data Pipeline — AI Technique #1: Schema Extraction + RAG Embedding

#### Upload a dataset (CSV or Excel)

```bash
curl -X POST http://localhost:8000/datasets/upload \
  -H "Authorization: Bearer <token>" \
  -F "file=@your_data.csv"
```

Response includes the full inferred schema — column names, types (`integer`, `float`, `string`, `datetime`, `boolean`), nullability, null counts, and sample values. The schema is also chunked and embedded into ChromaDB for downstream RAG queries.

#### List your datasets

```bash
curl http://localhost:8000/datasets \
  -H "Authorization: Bearer <token>"
```

#### Get a dataset's schema

```bash
curl http://localhost:8000/datasets/<id> \
  -H "Authorization: Bearer <token>"
```

#### Ingest documentation into ChromaDB

```bash
curl -X POST http://localhost:8000/docs/upload \
  -H "Authorization: Bearer <token>" \
  -F "file=@data_dictionary.md"
```

Supported formats: `.txt`, `.md`, `.rst` (max 5 MB). Documents are chunked and embedded alongside dataset schemas so the AI can retrieve relevant context when answering questions.

---

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `DATABASE_URL` | ✅ | — | PostgreSQL connection string |
| `JWT_SECRET` | ✅ | — | Secret key for signing JWTs |
| `OPENAI_API_KEY` | ❌ | *(empty)* | OpenAI key for embeddings; blank uses local model |
| `CHROMA_HOST` | ❌ | *(empty)* | ChromaDB server host; blank uses embedded client |
| `CHROMA_PORT` | ❌ | `8001` | ChromaDB server port |
| `CHROMA_DB_DIR` | ❌ | `/data/chroma` | Persistent path for embedded ChromaDB |
| `UPLOAD_DIR` | ❌ | `/data/uploads` | Where uploaded files are stored |
| `FRONTEND_URL` | ❌ | `http://localhost:3000` | Allowed CORS origin |

---

## Project Structure

```
.
├── backend/
│   ├── app/
│   │   ├── core/
│   │   ├── models/
│   │   ├── routers/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── database.py
│   │   └── main.py
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── docs/
├── frontend/
├── docker-compose.yml
├── .env.example
└── README.md
```

## What is included

| Folder / File | Purpose |
| ------------- | ------- |
| `frontend/` | React user interface (scaffold) |
| `backend/` | FastAPI backend and AI logic |
| `backend/app/services/schema_extractor.py` | Infers column names, types, nullability from CSV/Excel |
| `backend/app/services/chroma_client.py` | ChromaDB collection setup with OpenAI or local embeddings |
| `backend/app/services/embedding_service.py` | Chunks schema/doc text and upserts into ChromaDB |
| `docs/` | Project documents and diagrams |
| `.env.example` | Sample environment settings |
