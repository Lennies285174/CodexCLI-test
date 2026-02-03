from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


EXPECTED_SKILL_KEYS = {"languages", "frameworks", "datastores", "cloud", "tools"}


def _assert_non_empty_string(value: object, field: str) -> None:
    assert isinstance(value, str), f"{field} must be a string"
    assert value.strip(), f"{field} must be non-empty"


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_portfolio_payload_shape() -> None:
    response = client.get("/api/portfolio")
    assert response.status_code == 200
    payload = response.json()

    assert isinstance(payload, dict)
    for key in ["hero", "about", "projects", "skills", "contact"]:
        assert key in payload

    hero = payload["hero"]
    assert isinstance(hero, dict)
    _assert_non_empty_string(hero.get("name"), "hero.name")
    _assert_non_empty_string(hero.get("title"), "hero.title")
    _assert_non_empty_string(hero.get("tagline"), "hero.tagline")
    _assert_non_empty_string(hero.get("location"), "hero.location")
    cta = hero.get("cta")
    assert isinstance(cta, dict), "hero.cta must be an object"
    _assert_non_empty_string(cta.get("label"), "hero.cta.label")
    _assert_non_empty_string(cta.get("href"), "hero.cta.href")

    about = payload["about"]
    assert isinstance(about, dict)
    _assert_non_empty_string(about.get("summary"), "about.summary")
    highlights = about.get("highlights")
    assert isinstance(highlights, list), "about.highlights must be a list"
    assert highlights, "about.highlights must not be empty"
    for item in highlights:
        _assert_non_empty_string(item, "about.highlights[]")

    projects = payload["projects"]
    assert isinstance(projects, list)
    assert projects, "projects must not be empty"
    for project in projects:
        assert isinstance(project, dict)
        _assert_non_empty_string(project.get("id"), "project.id")
        _assert_non_empty_string(project.get("name"), "project.name")
        _assert_non_empty_string(project.get("description"), "project.description")
        _assert_non_empty_string(project.get("impact"), "project.impact")
        stack = project.get("stack")
        assert isinstance(stack, list), "project.stack must be a list"
        assert stack, "project.stack must not be empty"
        for item in stack:
            _assert_non_empty_string(item, "project.stack[]")
        links = project.get("links")
        assert isinstance(links, dict), "project.links must be an object"
        _assert_non_empty_string(links.get("demo"), "project.links.demo")
        _assert_non_empty_string(links.get("repo"), "project.links.repo")
        assert isinstance(project.get("featured"), bool), "project.featured must be bool"

    skills = payload["skills"]
    assert isinstance(skills, dict)
    assert set(skills.keys()) == EXPECTED_SKILL_KEYS
    for key, items in skills.items():
        assert isinstance(items, list), f"skills.{key} must be a list"
        assert items, f"skills.{key} must not be empty"
        for item in items:
            _assert_non_empty_string(item, f"skills.{key}[]")

    contact = payload["contact"]
    assert isinstance(contact, dict)
    _assert_non_empty_string(contact.get("email"), "contact.email")
    _assert_non_empty_string(contact.get("phone"), "contact.phone")
    _assert_non_empty_string(contact.get("location"), "contact.location")
    _assert_non_empty_string(contact.get("availability"), "contact.availability")
    social = contact.get("social")
    assert isinstance(social, dict), "contact.social must be an object"
    _assert_non_empty_string(social.get("github"), "contact.social.github")
    _assert_non_empty_string(social.get("linkedin"), "contact.social.linkedin")
