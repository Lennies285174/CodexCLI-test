import socket
import sys
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from playwright.sync_api import expect


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

def _get_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _wait_for_port(port: int, host: str = "127.0.0.1", timeout: float = 5.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.25)
            try:
                sock.connect((host, port))
                return True
            except OSError:
                time.sleep(0.1)
    return False


@pytest.fixture(scope="session")
def server_url() -> str:
    port = _get_free_port()
    config = uvicorn.Config("main:app", host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    if not _wait_for_port(port):
        server.should_exit = True
        thread.join(timeout=2)
        raise RuntimeError("Server did not start in time")

    yield f"http://127.0.0.1:{port}"

    server.should_exit = True
    thread.join(timeout=5)


def test_portfolio_sections_render(page, server_url):
    page.goto(server_url, wait_until="domcontentloaded")

    expect(page.locator("header.hero")).to_be_visible()
    for section_id in ["about", "projects", "skills", "contact"]:
        expect(page.locator(f"section#{section_id}")).to_be_visible()

    project_card = page.locator(".project-card").filter(has_text="Observability Hub")
    expect(project_card).to_be_visible()

    contact_link = page.locator('#contact a[href^="mailto:"]')
    expect(contact_link).to_be_visible()
