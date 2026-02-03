# One Pager Portfolio

FastAPI backend serving a no-build React frontend (via CDN) and a sample portfolio API.

## Prerequisites
- Python 3.10+
- uv

## Local setup
Install dependencies into the local `.venv`:

```
uv sync
```

## Run backend (API + frontend)
The frontend is served by FastAPI at `/` and the API is at `/api/portfolio`.

```
uv run uvicorn main:app --reload
```

Open in your browser:
- Frontend: http://127.0.0.1:8000
- API: http://127.0.0.1:8000/api/portfolio

## Run frontend (no build)
No separate frontend dev server is required. Start the backend as above and open the frontend URL in a browser.

## Tests
Unit/integration tests (API):

```
uv run pytest tests/test_api.py
```

Playwright end-to-end tests:

```
uv run playwright install
uv run pytest tests/test_e2e.py
```

## Environment variables
None required.
