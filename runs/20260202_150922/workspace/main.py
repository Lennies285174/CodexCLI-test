from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field


class Link(BaseModel):
    label: str = Field(..., examples=["GitHub"])
    url: str = Field(..., examples=["https://github.com/janedoe"])


class Hero(BaseModel):
    name: str = Field(..., examples=["Jordan Lee"])
    role: str = Field(..., examples=["Backend Developer"])
    tagline: str = Field(..., examples=["Building reliable APIs and data pipelines."])
    location: str = Field(..., examples=["Seattle, WA"])
    links: list[Link]


class About(BaseModel):
    summary: str = Field(..., examples=["I design scalable services and data workflows."])
    highlights: list[str]


class Project(BaseModel):
    title: str = Field(..., examples=["Observability Hub"])
    description: str = Field(
        ..., examples=["Centralized metrics and alerting for microservices."]
    )
    stack: list[str]
    links: list[Link]
    featured: bool = True


class SkillGroup(BaseModel):
    category: str = Field(..., examples=["Frameworks"])
    items: list[str]


class Contact(BaseModel):
    email: str = Field(..., examples=["hello@jordanlee.dev"])
    phone: str | None = Field(None, examples=["+1-555-0100"])
    location: str = Field(..., examples=["Seattle, WA"])
    availability: str = Field(..., examples=["Open to full-time roles"])
    links: list[Link]


class Portfolio(BaseModel):
    hero: Hero
    about: About
    projects: list[Project]
    skills: list[SkillGroup]
    contact: Contact


app = FastAPI(title="Portfolio API", version="1.0.0")

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


SAMPLE_PORTFOLIO = Portfolio(
    hero=Hero(
        name="Jordan Lee",
        role="Backend Developer",
        tagline="Building reliable APIs and data pipelines.",
        location="Seattle, WA",
        links=[
            Link(label="GitHub", url="https://github.com/jordanlee"),
            Link(label="LinkedIn", url="https://www.linkedin.com/in/jordanlee"),
            Link(label="Resume", url="https://example.com/resume.pdf"),
        ],
    ),
    about=About(
        summary=(
            "Backend engineer focused on clean architecture, fast delivery, and "
            "observability-first systems."
        ),
        highlights=[
            "8+ years building APIs and internal platforms",
            "Designed event-driven systems handling 50M+ events/day",
            "Mentored teams on testing, reliability, and DX",
        ],
    ),
    projects=[
        Project(
            title="Observability Hub",
            description="Centralized metrics, logging, and alerting for microservices.",
            stack=["FastAPI", "OpenTelemetry", "Prometheus", "Grafana"],
            links=[
                Link(label="Case Study", url="https://example.com/observability"),
                Link(label="GitHub", url="https://github.com/jordanlee/obs-hub"),
            ],
            featured=True,
        ),
        Project(
            title="Payments Orchestrator",
            description="Unified payment routing with retries and reconciliation.",
            stack=["Python", "PostgreSQL", "Redis", "Celery"],
            links=[
                Link(label="Overview", url="https://example.com/payments"),
            ],
            featured=True,
        ),
        Project(
            title="Data Quality Monitor",
            description="Automated checks and anomaly detection for ETL pipelines.",
            stack=["Python", "DuckDB", "dbt"],
            links=[
                Link(label="GitHub", url="https://github.com/jordanlee/data-quality"),
            ],
            featured=False,
        ),
    ],
    skills=[
        SkillGroup(category="Languages", items=["Python", "SQL", "TypeScript"]),
        SkillGroup(category="Frameworks", items=["FastAPI", "Django", "Flask"]),
        SkillGroup(category="Data", items=["PostgreSQL", "Redis", "Kafka"]),
        SkillGroup(category="Tools", items=["Docker", "Terraform", "GitHub Actions"]),
    ],
    contact=Contact(
        email="hello@jordanlee.dev",
        phone="+1-555-0100",
        location="Seattle, WA",
        availability="Open to full-time roles",
        links=[
            Link(label="Email", url="mailto:hello@jordanlee.dev"),
            Link(label="Calendar", url="https://example.com/calendar"),
        ],
    ),
)


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    return HTMLResponse((STATIC_DIR / "index.html").read_text(encoding="utf-8"))


@app.get("/api/portfolio", response_model=Portfolio)
def get_portfolio() -> Portfolio:
    return SAMPLE_PORTFOLIO
