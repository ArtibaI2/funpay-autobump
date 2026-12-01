"""
HTTP endpoint for serverless / free web hosting (Vercel, Render, etc.).
Protected by BUMP_SECRET query param (?secret=...) or header (X-Bump-Secret).
"""

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse

# Ensure repository root is importable
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from autobump.autobump import (
    BASE_URL,
    create_session,
    get_active_nodes,
    get_app_data,
    raise_node,
)


def run_bump() -> tuple[int, dict]:
    golden_key = os.environ.get("FUNPAY_GOLDEN_KEY", "").strip()
    if not golden_key:
        return 500, {"ok": False, "error": "FUNPAY_GOLDEN_KEY is not configured"}

    session = create_session(golden_key)
    home = session.get(f"{BASE_URL}/", timeout=20)
    home.raise_for_status()

    app_data = get_app_data(home.text)
    user_id = int(app_data.get("userId") or 0)
    csrf_token = app_data.get("csrf-token", "")

    if user_id == 0:
        return 401, {"ok": False, "error": "FunPay authentication failed (userId=0)"}

    nodes = get_active_nodes(session, user_id)
    if not nodes:
        return 200, {"ok": True, "user_id": user_id, "raised": [], "message": "No active lots"}

    def _safe_raise(nid: str) -> str:
        try:
            return raise_node(session, nid, csrf_token)
        except Exception as exc:
            return f"node {nid}: error ({exc})"

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(_safe_raise, nodes))

    return 200, {"ok": True, "user_id": user_id, "raised": results}


class handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        expected_secret = os.environ.get("BUMP_SECRET", "").strip()
        if expected_secret:
            parsed = urlparse(self.path)
            query_secret = (parse_qs(parsed.query).get("secret") or [""])[0]
            header_secret = self.headers.get("X-Bump-Secret", "")
            if query_secret != expected_secret and header_secret != expected_secret:
                self._send_json(403, {"ok": False, "error": "Forbidden"})
                return

        try:
            status, payload = run_bump()
            self._send_json(status, payload)
        except Exception as exc:
            self._send_json(500, {"ok": False, "error": str(exc)})

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
