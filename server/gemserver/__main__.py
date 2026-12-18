"""Runs Gem Garden's server until stopped.

    python -m server.gemserver --lake lake_server --port 8081

In Docker: docker compose run --rm --service-ports server
"""
import argparse
import pathlib
import signal
import time

from .app import ROOT, Server, serve


def main() -> None:
    ap = argparse.ArgumentParser(description="Gem Garden's game server (Chapter 7).")
    ap.add_argument("--lake", type=pathlib.Path, default=ROOT / "lake_server")
    ap.add_argument("--port", type=int, default=8081)
    ap.add_argument("--state", type=pathlib.Path, help="the server's database (default: beside the lake, "
                                                       "or in GEMSERVER_STATE_DIR)")
    a = ap.parse_args()
    # docker compose stop sends SIGTERM: flush on it just as on Ctrl+C.
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt))
    app = Server(a.lake, state=a.state)
    httpd = serve(app, port=a.port)
    print(f"Gem Garden's server on port {a.port}, writing to {a.lake}/. Ctrl+C to stop.", flush=True)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        app.handle("POST", "/v1/admin/flush", {}, {}, time.time())
        httpd.shutdown()
        print("Flushed and stopped.", flush=True)


if __name__ == "__main__":
    main()
