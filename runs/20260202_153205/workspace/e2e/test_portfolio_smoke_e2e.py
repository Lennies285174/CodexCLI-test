import socket
import threading
import time

import pytest
import uvicorn
from playwright.sync_api import expect

from app.main import app

SECTION_LINKS = [
    ("hero", "Home"),
    ("about", "About"),
    ("projects", "Projects"),
    ("skills", "Skills"),
    ("contact", "Contact"),
]


def _get_free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


@pytest.fixture(scope="session")
def server_url() -> str:
    port = _get_free_port()
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config=config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    deadline = time.time() + 5
    while not server.started and time.time() < deadline:
        time.sleep(0.05)

    if not server.started:
        server.should_exit = True
        thread.join(timeout=2)
        raise RuntimeError("Uvicorn server failed to start for e2e tests.")

    yield f"http://127.0.0.1:{port}"

    server.should_exit = True
    thread.join(timeout=5)


def _wait_for_section_near_top(page, section_id: str, max_top: int = 160) -> None:
    page.wait_for_function(
        """
        ({ id, maxTop }) => {
          const el = document.getElementById(id);
          if (!el) return false;
          const rect = el.getBoundingClientRect();
          return rect.top >= 0 && rect.top <= maxTop;
        }
        """,
        {"id": section_id, "maxTop": max_top},
        timeout=8000,
    )


def test_portfolio_smoke_nav_anchors(page, server_url: str) -> None:
    page.goto(f"{server_url}/", wait_until="domcontentloaded")
    page.locator(".hero-title").wait_for(timeout=10000)

    for section_id, _label in SECTION_LINKS:
        expect(page.locator(f"#{section_id}")).to_be_visible()

    nav = page.locator(".nav")
    for section_id, label in SECTION_LINKS:
        nav.get_by_role("link", name=label).click()
        page.wait_for_function(
            "expected => window.location.hash === expected",
            f"#{section_id}",
            timeout=5000,
        )
        _wait_for_section_near_top(page, section_id)
