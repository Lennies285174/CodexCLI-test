from pathlib import Path
from typing import Any, Dict

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Portfolio API", version="1.0.0")

STATIC_DIR = Path(__file__).resolve().parent / "static"

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

PORTFOLIO_DATA: Dict[str, Any] = {
    "hero": {
        "name": "Avery Park",
        "title": "Backend Engineer",
        "tagline": "Designing resilient APIs and data systems.",
        "location": "Chicago, IL",
        "cta": {"label": "View projects", "href": "#projects"},
    },
    "about": {
        "summary": (
            "Backend-focused engineer with a track record of building reliable, "
            "observable, and well-documented services. I focus on clean domain "
            "models, clear APIs, and pragmatic performance wins."
        ),
        "highlights": [
            "10+ years shipping production APIs",
            "Hands-on with data pipelines and observability",
            "Mentors teams on testing and reliability",
        ],
    },
    "projects": [
        {
            "id": "insight-lake",
            "name": "Insight Lake",
            "description": "Streaming ingestion and query API for product analytics.",
            "stack": ["FastAPI", "PostgreSQL", "Redis", "Kafka"],
            "impact": "99.95% uptime and 40% faster dashboards.",
            "links": {
                "demo": "https://example.com/insight-lake",
                "repo": "https://github.com/example/insight-lake",
            },
            "featured": True,
        },
        {
            "id": "cargo-signal",
            "name": "Cargo Signal",
            "description": "Fleet tracking service with realtime ETA and anomaly alerts.",
            "stack": ["FastAPI", "TimescaleDB", "AWS", "SQS"],
            "impact": "Reduced missed deliveries by 18%.",
            "links": {
                "demo": "https://example.com/cargo-signal",
                "repo": "https://github.com/example/cargo-signal",
            },
            "featured": True,
        },
        {
            "id": "relay-status",
            "name": "Relay Status",
            "description": "Service health dashboard with incident timelines.",
            "stack": ["FastAPI", "SQLite", "Docker"],
            "impact": "Cut triage time by 25%.",
            "links": {
                "demo": "https://example.com/relay-status",
                "repo": "https://github.com/example/relay-status",
            },
            "featured": False,
        },
    ],
    "skills": {
        "languages": ["Python", "Go", "TypeScript", "SQL"],
        "frameworks": ["FastAPI", "Django", "Flask"],
        "datastores": ["PostgreSQL", "Redis", "SQLite"],
        "cloud": ["AWS", "Docker", "Kubernetes"],
        "tools": ["GitHub Actions", "Terraform", "Prometheus", "Grafana"],
    },
    "contact": {
        "email": "hello@example.com",
        "phone": "+1-555-555-5555",
        "location": "Chicago, IL",
        "availability": "Open to backend and platform roles.",
        "social": {
            "github": "https://github.com/example",
            "linkedin": "https://linkedin.com/in/example",
        },
    },
}


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    return HTMLResponse((STATIC_DIR / "index.html").read_text(encoding="utf-8"))


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/api/portfolio")
def get_portfolio() -> Dict[str, Any]:
    return PORTFOLIO_DATA
