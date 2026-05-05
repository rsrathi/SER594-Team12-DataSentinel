# Team Contributions

> **Note:** Project proposal and system architecture were collaborative efforts contributed to equally by all four team members.

---

## Sakshi Agarwal
| Area | Contribution |
|------|-------------|
| Repository & DevOps | Initial repo setup, Docker environment, README |
| RAG Pipeline | ChromaDB schema indexing, retrieval, `chroma_client.py` |
| LLM Integration | Groq/Llama 3.3 70B: prompt builder, SQL execution service, query router | | LLM self-critique loop and metrics |
| Frontend | Full redesign: sidebar layout, SVG icons, chart visualization, dataset management | audit log frontend merge |
| Features | Dynamic query suggestions, query count tracking, chart rendering fixes | schema alignment and test case updates |
| Testing | Test suite expansion: additional test cases across multiple modules |
| Bug Fixes | CORS fix, demo seed user on startup, non-fatal ChromaDB indexing | dataset fix | env configuration |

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
| Documentation | Updated README | Updated Contributions.md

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
| Security | bcrypt 72-byte password limit fix and `max_length` validation |
| Testing | pytest configuration and auth middleware tests |
| CORS | Resolved CORS port issues for local development | expanded test suites with additional test cases |
| CORS | Resolved CORS port issues for local development |  
| Audit Log | Implemented audit log backend | 
| Report Downloads | Implemented downloadable reports in Excel and PDF formats |
| Bug Fixes | Fixed error message display on query answer response | 

---