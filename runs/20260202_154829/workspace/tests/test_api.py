from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_portfolio_schema():
    response = client.get("/api/portfolio")
    assert response.status_code == 200
    data = response.json()

    assert set(data.keys()) == {"hero", "projects", "skills", "contact"}

    hero = data["hero"]
    assert isinstance(hero["name"], str)
    assert isinstance(hero["highlights"], list)

    projects = data["projects"]
    assert isinstance(projects, list)
    assert len(projects) >= 1
    assert "name" in projects[0]
    assert "stack" in projects[0]

    skills = data["skills"]
    assert isinstance(skills, list)
    assert len(skills) >= 1
    assert "category" in skills[0]

    contact = data["contact"]
    assert "email" in contact
    assert "links" in contact
