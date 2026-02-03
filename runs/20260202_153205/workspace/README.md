# One Pager Portfolio

FastAPI backend that serves a React (CDN, no-build) one-page portfolio.

## Requirements
- Python 3.11+
- uv

## Setup
```bash
uv sync --extra dev
```

## Run (dev)
### Backend API + frontend (recommended)
```bash
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
- Frontend: http://127.0.0.1:8000/
- Health check: http://127.0.0.1:8000/health
- API: http://127.0.0.1:8000/api/portfolio

### Frontend-only static preview (optional)
```bash
uv run python -m http.server 5173 --directory app/static
```
Note: API calls will fail unless you run the backend on the same origin.

## Tests
### Unit/integration tests
```bash
uv run pytest tests
```

### E2E tests (Playwright)
```bash
uv run playwright install
uv run pytest e2e
```

### All tests
```bash
uv run pytest
```
