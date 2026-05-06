# Team Contributions

> **Note:** Project proposal and system architecture were collaborative efforts contributed to equally by all four team members.
>
---

## Sakshi Agarwal
| Area | Contribution |
|------|-------------|
| Repository & DevOps | Initial repo setup, Docker environment, README |
| RAG Pipeline | ChromaDB schema indexing, retrieval, `chroma_client.py` |
| LLM Integration | Groq/Llama 3.3 70B: prompt builder, SQL execution service, query router; self-critique loop wiring |
| AI Evaluation Module | Evaluation scripts: SQL correctness rate and Precision@K metrics with baseline comparison |
| Anomaly Detection | Implemented `anomaly_detection.py` service (duplicate rows, high null ratio, IQR outliers with exact values); wired into query pipeline; stored anomaly JSON in audit log; surfaced signals on Query page and Audit Log page |
| System Metrics | p50/p95 latency tracking, error rate, and test coverage measurement |
| Frontend | Full redesign: sidebar layout, SVG icons, chart visualization, dataset management; audit log frontend merge |
| Features | Dynamic query suggestions, query count tracking, chart rendering fixes; schema alignment and test case updates |
| Deployment | Public deployment to Render (backend, Docker) and Vercel (frontend); production environment configuration and end-to-end deployment verification |
| Bug Fixes | CORS fix, demo seed user on startup, non-fatal ChromaDB indexing; dataset fix; env configuration |

---

## Bhavisha Sondagar
| Area | Contribution |
|------|-------------|
| Frontend Scaffold | React/TypeScript app with routing and page structure |
| Auth UI | Login/register forms with JWT integration and protected route wrapper |
| Upload Page | Dataset upload page with file picker and backend integration |
| Query Page | Query page with dataset selection and backend integration |
| UI Polish | Query result styling and dataset selection UI |
| Audit Log Frontend | Implemented audit log frontend view |
| Schema Validation | Expected vs. uploaded schema validation endpoint |
| CI/CD | GitHub Actions CI pipeline: run backend pytest on push and pull request | gitignore for SQLite test databases and pytest artifacts |
| Documentation | Updated README and Contributions

---

## Disha Kempegowda
| Area | Contribution |
|------|-------------|
| Data Models | Dataset and DatasetColumn SQLAlchemy models and Pydantic schemas |
| Data Pipeline | Data pipeline feature branch and service files |
| API Wiring | Wired auth, dataset, and docs routers into the main app |
| Docker | Docker-compose healthchecks and service dependencies |
| LLM Query Engine | LLM self-critique loop, SQL runner, and query endpoint |
| Report Downloads | Merged downloaded reports feature (Excel and PDF export) |
| Bug Fixes | Merged error message fix on query answer |  reviewed and merged audit log backend |
---

## Roshani Shriniwas Rathi
| Area | Contribution |
|------|-------------|
| Auth APIs | Signup, login, `/auth/me` endpoints using FastAPI, PostgreSQL, and JWT |
| Middleware | JWT authentication middleware and `middleware.py` fixes |
| User Model | `user_type` field on User model and auth schema updates |
| Security | bcrypt 72-byte password limit fix, and bcrypt/httpx version conflict fix for Docker compatibility |
| Testing | pytest configuration, auth middleware tests, and expanded test suites with additional test cases |
| CORS | Resolved CORS port issues for localhost:4173 and localhost:5173 |
| Audit Log | Implemented audit log backend |
| Report Downloads | Implemented downloadable reports in Excel and PDF formats |
| Final Code Cleanup | Ran formatting checks, verified no secrets committed, confirmed env vars and dependencies complete, removed submission-risk issues |
| Bug Fixes | Fixed error message display on query answer response; fixed cross-platform dataset upload flow; fixed file upload issue |

---
