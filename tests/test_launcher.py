import importlib.machinery
import importlib.util
from pathlib import Path

LAUNCHER = Path(__file__).resolve().parent.parent / "launcher.pyw"
_loader = importlib.machinery.SourceFileLoader("launcher", str(LAUNCHER))
_spec = importlib.util.spec_from_loader("launcher", _loader)
launcher = importlib.util.module_from_spec(_spec)
_loader.exec_module(launcher)


def test_server_cmd_exact():
    python = Path("py") / "python.exe"
    assert launcher.server_cmd(python, 8502) == [
        str(python), "-m", "uvicorn", "server.main:app",
        "--host", "127.0.0.1", "--port", "8502",
    ]


def test_wait_ready_returns_false_when_server_exited():
    class Dead:
        def poll(self):
            return 1

    assert launcher.wait_ready("http://127.0.0.1:1", Dead(), timeout=5.0) is False
