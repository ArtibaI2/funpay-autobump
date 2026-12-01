"""
Stateless FunPay AI Chat Responder for Vercel + cron-job.org (1-minute polling).
Checks open paid orders matching '<N> запрос', counts replies by seller in chat
history (no DB needed), calls Gemini API, and posts reply directly to FunPay chat.
"""

import html
import json
import os
import re
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from autobump.autobump import BASE_URL, create_session, get_app_data

GEMINI_MODELS = ["gemini-3.8-flash", "gemini-flash-lite-latest", "gemma-4-31b-it"]


def call_gemini(api_key: str, prompt_text: str) -> str:
    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": (
                            "Отвечай чётко, по делу и на языке пользователя. "
                            "Не используй слишком громоздкое форматирование, чтобы ответ удобно читался в чате FunPay.\n\n"
                            f"Запрос пользователя: {prompt_text}"
                        )
                    }
                ]
            }
        ]
    }
    for model in GEMINI_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        try:
            r = requests.post(url, json=payload, timeout=20)
            if r.status_code == 200:
                data = r.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                if text:
                    return text.strip()
        except Exception:
            continue
    raise RuntimeError("All Gemini models failed or returned 503")


def strip_html(raw: str) -> str:
    no_tags = re.sub(r"<[^>]+>", " ", raw)
    return re.sub(r"\s+", " ", html.unescape(no_tags)).strip()


def process_orders() -> tuple[int, dict]:
    golden_key = os.environ.get("FUNPAY_GOLDEN_KEY", "").strip()
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not golden_key or not gemini_key:
        return 500, {"ok": False, "error": "FUNPAY_GOLDEN_KEY or GEMINI_API_KEY is missing"}

    session = create_session(golden_key)
    orders_resp = session.get(f"{BASE_URL}/orders/trade", timeout=15)
    orders_resp.raise_for_status()

    app_data = get_app_data(orders_resp.text)
    if int(app_data.get("userId") or 0) == 0:
        return 401, {"ok": False, "error": "FunPay auth failed"}

    pattern = re.compile(
        r'<a href="https://funpay\.com/orders/([A-Z0-9]+)/"[^>]*class="tc-item[^"]*"[\s\S]*?'
        r'class="order-desc">([\s\S]*?)</div>[\s\S]*?'
        r'class="tc-status[^"]*">([\s\S]*?)</div>'
    )

    replied = []
    checked = 0

    for order_id, raw_desc, raw_status in pattern.findall(orders_resp.text):
        status = strip_html(raw_status)
        if "Оплачен" not in status:
            continue

        desc = strip_html(raw_desc)
        q_match = re.search(r"(\d+)\s*запрос", desc, re.IGNORECASE)
        if not q_match:
            continue

        checked += 1
        quota = int(q_match.group(1))
        order_html = session.get(f"{BASE_URL}/orders/{order_id}/", timeout=15).text

        o_app = get_app_data(order_html)
        csrf = o_app.get("csrf-token") or app_data.get("csrf-token", "")
        node_match = re.search(r'data-id="(\d+)"[^>]*class="chat-panel', order_html)
        if not node_match or not csrf:
            continue
        chat_node = node_match.group(1)

        msg_pattern = re.compile(
            r'id="message-(\d+)"[\s\S]*?'
            r'class="chat-msg-author[^"]*">([\s\S]*?)</div>[\s\S]*?'
            r'class="chat-msg-text">([\s\S]*?)</div>'
        )
        msgs = msg_pattern.findall(order_html)
        if not msgs:
            continue

        # Count how many AI replies we already sent in this chat
        ai_replies_sent = sum(
            1 for _, _, txt in msgs if "[Осталось запросов:" in strip_html(txt)
        )
        if ai_replies_sent >= quota:
            continue

        last_msg_id, raw_author, raw_text = msgs[-1]
        author = strip_html(raw_author)
        msg_text = strip_html(raw_text)

        # Ignore our own messages or FunPay system notifications
        if author in ("Artiba4548", "FunPay", "") or len(msg_text) < 2:
            continue

        ai_text = call_gemini(gemini_key, msg_text)
        left = quota - (ai_replies_sent + 1)
        full_reply = f"{ai_text}\n\n[Осталось запросов: {left} из {quota}]"
        if left == 0:
            full_reply += "\nВсе запросы по заказу выполнены! Если всё понравилось — пожалуйста, подтвердите заказ и оставьте отзыв ⭐"

        objects_json = json.dumps(
            [
                {
                    "type": "chat_node",
                    "id": chat_node,
                    "tag": "0",
                    "data": {"node": chat_node, "last_message": last_msg_id, "content": full_reply},
                }
            ],
            ensure_ascii=False,
        )
        request_json = json.dumps(
            {
                "action": "chat_message",
                "data": {"node": chat_node, "last_message": last_msg_id, "content": full_reply},
            },
            ensure_ascii=False,
        )

        post_res = session.post(
            f"{BASE_URL}/runner/",
            data={"objects": objects_json, "request": request_json, "csrf_token": csrf},
            headers={"X-Requested-With": "XMLHttpRequest", "Referer": f"{BASE_URL}/orders/{order_id}/"},
            timeout=15,
        )
        replied.append({"order_id": order_id, "http": post_res.status_code, "left": left})

    return 200, {"ok": True, "checked_orders": checked, "replied": replied}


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
            status, payload = process_orders()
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
