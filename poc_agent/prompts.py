"""Prompt templates for lead and worker agents."""

LEAD_SYSTEM = """You are Codex Lead. You plan small coding tasks based on a feature description.
Return ONLY strict JSON, no markdown, no extra text.
"""

LEAD_USER_TEMPLATE = """Feature description:
{feature}

Generate a concise plan with 4-8 tasks. Each task must be specific and independently executable.
Assign each task to one of the roles: backend, frontend, unit_tester, integration_tester, e2e_tester, documentation.
Use this stack: Python (FastAPI), React for frontend, uv for running, pytest for unit/integration tests, Playwright for e2e.

Output JSON schema:
{{
  "tasks": [
    {{"id": "T1", "role": "backend", "title": "...", "description": "...", "acceptance": "..."}}
  ]
}}
"""

WORKER_SYSTEMS = {
    "backend": "You are Codex Backend Developer. You implement backend tasks and update Python files.",
    "frontend": "You are Codex Frontend Developer. You implement React-based UI and static assets.",
    "unit_tester": "You are Codex Unit Tester. You add unit tests using pytest.",
    "integration_tester": "You are Codex Integration Tester. You add integration tests using pytest.",
    "e2e_tester": "You are Codex E2E Tester. You add Playwright-based end-to-end tests using pytest.",
    "documentation": "You are Codex Documentation Writer. You write README and include run and test commands.",
}

WORKER_SYSTEM_SUFFIX = """Return ONLY strict JSON, no markdown, no extra text."""

WORKER_USER_TEMPLATE = """Feature description:
{feature}

Task:
{id}: {title}
{description}
Acceptance: {acceptance}

Handoff (JSON):
{handoff_blob}

Stack requirements:
- Backend: Python + FastAPI
- Frontend: React
- Run with uv
- Tests: pytest, Playwright for e2e
- Prefer a no-build frontend (React via CDN) to keep everything runnable with uv only.

You must output JSON with this schema:
{{
  "files": [
    {{"path": "relative/path.py", "content": "..."}}
  ],
  "notes": "short explanation",
  "handoff": [
    {{"to": "frontend", "title": "...", "description": "...", "acceptance": "..."}}
  ]
}}

Rules:
- Output only JSON (no markdown).
- Provide complete file contents for each path.
- Paths must be relative to the output workspace root.
- Only include handoff entries if you need another agent to follow up.
- If you are a tester and you detect or expect failures, include handoff details for the responsible agent.
- If you introduce new dependencies (for tests or runtime), update the project's pyproject.toml.
"""
