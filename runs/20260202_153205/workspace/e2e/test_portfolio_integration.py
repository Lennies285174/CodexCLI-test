import socket
import threading
import time

import httpx
import pytest
import uvicorn

from app.main import app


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
        raise RuntimeError("Uvicorn server failed to start for integration tests.")

    yield f"http://127.0.0.1:{port}"

    server.should_exit = True
    thread.join(timeout=5)


def test_portfolio_api_integration(page, server_url: str) -> None:
    api_response = httpx.get(f"{server_url}/api/portfolio", timeout=5.0)
    api_response.raise_for_status()
    payload = api_response.json()

    hero = payload.get("hero") or {}
    hero_name = hero.get("name")
    hero_tagline = hero.get("tagline")

    assert isinstance(hero_name, str) and hero_name.strip()
    assert isinstance(hero_tagline, str) and hero_tagline.strip()

    page.goto(f"{server_url}/", wait_until="domcontentloaded")

    brand_title = page.locator(".brand-title")
    brand_title.wait_for(timeout=10000)
    assert (brand_title.text_content() or "").strip() == hero_name

    hero_title = page.locator(".hero-title")
    hero_title.wait_for(timeout=10000)
    assert (hero_title.text_content() or "").strip() == hero_tagline
