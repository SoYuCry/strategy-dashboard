import pytest
import threading
import os
import time
import socket
from nicegui import ui


def wait_for_port(port: int, host: str = "127.0.0.1", timeout: float = 5.0):
    start_time = time.time()
    while time.time() - start_time < timeout:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex((host, port)) == 0:
                return True
        time.sleep(0.1)
    return False


@pytest.fixture(scope="session")
def server():
    port = 8081
    # Set the environment variable NiceGUI expects when running in tests
    os.environ["NICEGUI_SCREEN_TEST_PORT"] = str(port)

    # We need to import the app so routes are registered
    from strategy_dashboard.main import main

    thread = threading.Thread(
        target=ui.run,
        kwargs={
            "port": port,
            "show": False,
            "reload": False,
        },
    )
    thread.daemon = True
    thread.start()

    if not wait_for_port(port):
        raise RuntimeError(f"Server failed to start on port {port}")

    yield f"http://127.0.0.1:{port}"
    # NiceGUI thread will die when the process exits


@pytest.fixture(scope="session")
def dashboard_url(server):
    return server


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    return {
        **browser_context_args,
        "viewport": {"width": 1920, "height": 1080},
        "device_scale_factor": 2,
    }
