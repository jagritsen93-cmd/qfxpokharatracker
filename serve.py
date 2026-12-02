"""Run the dashboard on your own PC.

  python serve.py            just show the website at http://localhost:8000
  python serve.py --track    also run the tracker in the background (captures every 10 min)
"""
import argparse
import functools
import http.server
import os
import subprocess
import sys
import threading
import webbrowser

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = 8000


class NoCache(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *a):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--track", action="store_true", help="also run worker.py --loop")
    ap.add_argument("--port", type=int, default=PORT)
    a = ap.parse_args()

    worker = None
    if a.track:
        worker = subprocess.Popen([sys.executable, "worker.py", "--loop"], cwd=ROOT)

    handler = functools.partial(NoCache, directory=os.path.join(ROOT, "docs"))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", a.port), handler)
    url = f"http://localhost:{a.port}/"
    print(f"Dashboard: {url}   (Ctrl+C to stop)")
    threading.Timer(1, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
        if worker:
            worker.terminate()


if __name__ == "__main__":
    main()
