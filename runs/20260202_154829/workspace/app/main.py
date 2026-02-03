from typing import List

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


class Hero(BaseModel):
    name: str
    title: str
    tagline: str
    location: str
    availability: str
    highlights: List[str] = Field(default_factory=list)


class ProjectLink(BaseModel):
    label: str
    url: str


class Project(BaseModel):
    id: str
    name: str
    summary: str
    role: str
    year: int
    stack: List[str]
    links: List[ProjectLink] = Field(default_factory=list)


class SkillCategory(BaseModel):
    category: str
    items: List[str]


class ContactLink(BaseModel):
    label: str
    url: str


class Contact(BaseModel):
    email: str
    phone: str
    location: str
    links: List[ContactLink] = Field(default_factory=list)


class PortfolioResponse(BaseModel):
    hero: Hero
    projects: List[Project]
    skills: List[SkillCategory]
    contact: Contact


app = FastAPI(title="Portfolio API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost",
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

PORTFOLIO = PortfolioResponse(
    hero=Hero(
        name="Marek Wysocki",
        title="Backend Engineer",
        tagline="I build reliable APIs and data services for product teams.",
        location="Chicago, IL",
        availability="Open to new projects in 2026",
        highlights=[
            "8+ years building Python services",
            "Focus on latency, observability, and developer experience",
            "Comfortable owning systems end-to-end",
        ],
    ),
    projects=[
        Project(
            id="signal-ops",
            name="Signal Ops Platform",
            summary="Event-driven monitoring for critical workflows with real-time alerts.",
            role="Lead Backend Engineer",
            year=2025,
            stack=["Python", "FastAPI", "PostgreSQL", "Redis", "Kafka"],
            links=[
                ProjectLink(label="Case Study", url="https://example.com/signal-ops"),
                ProjectLink(label="Repo", url="https://example.com/signal-ops-repo"),
            ],
        ),
        Project(
            id="atlas-ingest",
            name="Atlas Ingest",
            summary="High-throughput ingestion pipeline for multi-tenant analytics.",
            role="Platform Engineer",
            year=2024,
            stack=["Python", "FastAPI", "ClickHouse", "S3"],
            links=[
                ProjectLink(label="Overview", url="https://example.com/atlas"),
            ],
        ),
        Project(
            id="care-flow",
            name="Care Flow API",
            summary="HIPAA-ready API suite for patient engagement workflows.",
            role="Backend Engineer",
            year=2023,
            stack=["Python", "Django", "PostgreSQL"],
            links=[
                ProjectLink(label="Docs", url="https://example.com/care-flow"),
            ],
        ),
    ],
    skills=[
        SkillCategory(
            category="Backend",
            items=["Python", "FastAPI", "Django", "REST", "gRPC"],
        ),
        SkillCategory(
            category="Data",
            items=["PostgreSQL", "Redis", "Kafka", "ClickHouse"],
        ),
        SkillCategory(
            category="Ops",
            items=["Docker", "Kubernetes", "Terraform", "Prometheus"],
        ),
    ],
    contact=Contact(
        email="hello@example.com",
        phone="+1 (312) 555-0199",
        location="Chicago, IL",
        links=[
            ContactLink(label="LinkedIn", url="https://linkedin.com/in/example"),
            ContactLink(label="GitHub", url="https://github.com/example"),
        ],
    ),
)


@app.get("/api/portfolio", response_model=PortfolioResponse)
def get_portfolio() -> PortfolioResponse:
    return PORTFOLIO
