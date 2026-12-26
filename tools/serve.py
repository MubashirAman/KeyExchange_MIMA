"""Reserve the actual listening socket before migrating or opening a browser."""

import os, sys, socket, threading, time, webbrowser, warnings
from pathlib import Path
import uvicorn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
# The course explicitly requires finite-field DH. The pinned release still supports it.
warnings.filterwarnings("ignore", message="Diffie-Hellman over finite fields.*")
from app.main import app


def serve():
    local = ROOT / ".run"
    local.mkdir(exist_ok=True, mode=0o700)
    marker = local / f"serving-{os.getpid()}"
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        if os.name == "posix":
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(("127.0.0.1", 8790))
        except OSError:
            sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        url = f"http://127.0.0.1:{port}/"
        marker.write_text(url)
        server = uvicorn.Server(
            uvicorn.Config(app, access_log=False, proxy_headers=False)
        )

        def monitor():
            while not server.started:
                time.sleep(0.1)
            print(
                "KeyExchange is ready at " + url + "  |  Use Stop or Ctrl+C to exit.",
                flush=True,
            )
            if "--no-browser" not in sys.argv:
                threading.Thread(
                    target=webbrowser.open, args=(url,), daemon=True
                ).start()
            while marker.exists():
                time.sleep(0.35)
            server.should_exit = True

        threading.Thread(target=monitor, daemon=True).start()
        try:
            server.run(sockets=[sock])
            if not server.started:
                sys.exit("Startup failed. Check database permissions and README.md.")
        finally:
            marker.unlink(missing_ok=True)


if __name__ == "__main__":
    serve()
