import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from main import Portfolio, app


client = TestClient(app)


REQUIRED_TOP_KEYS = {"hero", "about", "projects", "skills", "contact"}


def assert_link(link):
    assert isinstance(link, dict)
    assert set(link.keys()) >= {"label", "url"}
    assert isinstance(link["label"], str)
    assert isinstance(link["url"], str)


def test_portfolio_response_structure_and_types():
    response = client.get("/api/portfolio")
    assert response.status_code == 200

    content_type = response.headers.get("content-type", "")
    assert content_type.startswith("application/json")

    payload = response.json()
    assert isinstance(payload, dict)
    assert REQUIRED_TOP_KEYS.issubset(payload.keys())

    assert payload["hero"]["name"] == "Jordan Lee"
    assert payload["hero"]["role"] == "Backend Developer"
    assert payload["contact"]["email"] == "hello@jordanlee.dev"

    hero = payload["hero"]
    assert isinstance(hero, dict)
    assert isinstance(hero["name"], str)
    assert isinstance(hero["role"], str)
    assert isinstance(hero["tagline"], str)
    assert isinstance(hero["location"], str)
    assert isinstance(hero["links"], list)
    assert hero["links"]
    for link in hero["links"]:
        assert_link(link)

    about = payload["about"]
    assert isinstance(about, dict)
    assert isinstance(about["summary"], str)
    assert isinstance(about["highlights"], list)
    assert all(isinstance(item, str) for item in about["highlights"])

    projects = payload["projects"]
    assert isinstance(projects, list)
    assert projects
    for project in projects:
        assert isinstance(project, dict)
        assert set(project.keys()) >= {"title", "description", "stack", "links", "featured"}
        assert isinstance(project["title"], str)
        assert isinstance(project["description"], str)
        assert isinstance(project["stack"], list)
        assert all(isinstance(item, str) for item in project["stack"])
        assert isinstance(project["links"], list)
        assert all(isinstance(link, dict) for link in project["links"])
        for link in project["links"]:
            assert_link(link)
        assert isinstance(project["featured"], bool)

    skills = payload["skills"]
    assert isinstance(skills, list)
    assert skills
    for group in skills:
        assert isinstance(group, dict)
        assert set(group.keys()) >= {"category", "items"}
        assert isinstance(group["category"], str)
        assert isinstance(group["items"], list)
        assert all(isinstance(item, str) for item in group["items"])

    contact = payload["contact"]
    assert isinstance(contact, dict)
    assert isinstance(contact["email"], str)
    assert isinstance(contact["location"], str)
    assert isinstance(contact["availability"], str)
    assert isinstance(contact["links"], list)
    for link in contact["links"]:
        assert_link(link)
    if contact.get("phone") is not None:
        assert isinstance(contact["phone"], str)


def test_portfolio_schema_validation_missing_required_key():
    response = client.get("/api/portfolio")
    payload = response.json()
    payload.pop("hero", None)

    with pytest.raises(ValidationError):
        Portfolio.model_validate(payload)
