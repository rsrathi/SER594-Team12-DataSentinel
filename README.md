# DataSentinel

DataSentinel is an AI-powered data quality intelligence platform. It helps analysts and data engineers find data issues, audit data pipelines, and ask questions about datasets in plain English.

## Project
DataSentinel accepts data uploads and documentation. It uses AI to make SQL, check data quality, and build audit reports. The system keeps that work in a history log for each user.

## Repository
https://github.com/sakshi-agx17/SER594-Team12-DataSentinel

## Team
| Name | GitHub username |
| ---- | --------------- |
| Sakshi Agarwal | sakshi-agx17 |
| Bhavisha Sondagar | bsondaga |
| Disha Kempegowda | dkempego |
| Roshani Shriniwas Rathi | rsrathi |

## Setup Steps
1. Install Docker and Docker Compose.
2. Clone the repo.
3. Copy `.env.example` to `.env`.
4. Fill in the values in `.env`.
5. Run `docker-compose up --build`.
6. Open `http://localhost:3000` in your browser.

## Required Tools
- Docker
- Docker Compose
- Node.js 18+ (for frontend work)
- Python 3.11+ (for backend work)
- Git

## Environment File
This project uses `.env` for local settings and API keys.
Copy `.env.example` to `.env` and add your values.

## What is included
| Folder / File | Purpose |
| ------------- | ------- |
| `frontend/` | React user interface |
| `backend/` | FastAPI backend and AI logic |
| `docs/` | Project documents and diagrams |
| `.env.example` | Sample environment settings |