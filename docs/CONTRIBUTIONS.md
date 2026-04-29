# Team Contributions

> **Note:** Project proposal and system architecture were collaborative efforts contributed to equally by all four team members.

---

## Sakshi Agarwal
| Area | Contribution |
|------|-------------|
| Repository & DevOps | Initial repo setup, Docker environment, README |
| RAG Pipeline | ChromaDB schema indexing, retrieval, `chroma_client.py` |
| LLM Integration | Groq/Llama 3.3 70B: prompt builder, SQL execution service, query router |
| Frontend | Full redesign: sidebar layout, SVG icons, chart visualisation, dataset management |
| Features | Dynamic query suggestions, query count tracking, chart rendering fixes |
| Bug Fixes | CORS fix, demo seed user on startup, non-fatal ChromaDB indexing |

---

## Bhavisha Sondagar
| Area | Contribution |
|------|-------------|
| Frontend Scaffold | React/TypeScript app with routing and page structure |
| Auth UI | Login/register forms with JWT integration and protected route wrapper |
| Upload Page | Dataset upload page with file picker and backend integration |
| Query Page | Query page with dataset selection and backend integration |
| UI Polish | Query result styling and dataset selection UI |

---

## Disha Kempegowda
| Area | Contribution |
|------|-------------|
| Data Models | Dataset and DatasetColumn SQLAlchemy models and Pydantic schemas |
| Data Pipeline | Data pipeline feature branch and service files |
| API Wiring | Wired auth, dataset, and docs routers into the main app |
| Docker | Docker-compose healthchecks and service dependencies |

---

## Roshani Shriniwas Rathi
| Area | Contribution |
|------|-------------|
| Auth APIs | Signup, login, `/auth/me` endpoints using FastAPI, PostgreSQL, and JWT |
| Middleware | JWT authentication middleware and `middleware.py` fixes |
| User Model | `user_type` field on User model and auth schema updates |
| Security | bcrypt 72-byte password limit fix and `max_length` validation |
| Testing | pytest configuration and auth middleware tests |
| CORS | Resolved CORS port issues for local development |

---