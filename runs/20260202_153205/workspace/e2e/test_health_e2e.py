import socket
import threading
import time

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
        raise RuntimeError("Uvicorn server failed to start for e2e tests.")

    yield f"http://127.0.0.1:{port}"

    server.should_exit = True
    thread.join(timeout=5)


def test_health_e2e(page, server_url: str) -> None:
    response = page.goto(f"{server_url}/health")
    assert response is not None
    assert response.status == 200
    payload = response.json()
    assert payload == {"status": "ok"}
