"""
Lightweight FunPay Auto-Bump (Автоподнятие лотов).
Reads FUNPAY_GOLDEN_KEY from environment variable (never hardcode your key!).
Works on GitHub Actions, Alwaysdata, Serv00, PythonAnywhere, or locally.
"""

import html
import json
import os
import re
import sys
import time
import requests

BASE_URL = "https://funpay.com"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def create_session(golden_key: str) -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    session.cookies.set("golden_key", golden_key, domain=".funpay.com")
    return session


def get_app_data(page_html: str) -> dict:
    match = re.search(r'data-app-data="([^"]+)"', page_html)
    if not match:
        return {}
    return json.loads(html.unescape(match.group(1)))


def get_active_nodes(session: requests.Session, user_id: int) -> list[str]:
    resp = session.get(f"{BASE_URL}/users/{user_id}/", timeout=20)
    resp.raise_for_status()
    # Profile page already links each active category via /lots/<node_id>/trade
    direct_nodes = sorted(set(re.findall(r"https://funpay\.com/lots/(\d+)/trade", resp.text)))
    if direct_nodes:
        return direct_nodes

    offer_ids = sorted(set(re.findall(r"https://funpay\.com/lots/offer\?id=(\d+)", resp.text)))
    if not offer_ids:
        return []

    node_ids: set[str] = set()
    for offer_id in offer_ids:
        edit_resp = session.get(f"{BASE_URL}/lots/offerEdit?offer={offer_id}", timeout=20)
        m = re.search(r'name="node_id"\s+value="(\d+)"', edit_resp.text)
        if m:
            node_ids.add(m.group(1))
        time.sleep(0.3)
    return sorted(node_ids)


def raise_node(session: requests.Session, node_id: str, csrf_token: str) -> str:
    trade_resp = session.get(f"{BASE_URL}/lots/{node_id}/trade", timeout=20)
    trade_resp.raise_for_status()

    app_data = get_app_data(trade_resp.text)
    csrf = app_data.get("csrf-token") or csrf_token

    game_match = re.search(r'data-game="(\d+)"', trade_resp.text)
    if not game_match:
        return f"node {node_id}: game_id not found"
    game_id = game_match.group(1)

    res = session.post(
        f"{BASE_URL}/lots/raise",
        data={"game_id": game_id, "node_id": node_id},
        headers={
            "X-Requested-With": "XMLHttpRequest",
            "Referer": f"{BASE_URL}/lots/{node_id}/trade",
            "X-CSRF-Token": csrf,
        },
        timeout=20,
    )
    try:
        payload = res.json()
        msg = payload.get("msg") or payload
        return f"node {node_id} (game {game_id}): {msg}"
    except Exception:
        return f"node {node_id} (game {game_id}): HTTP {res.status_code}"


def main() -> int:
    golden_key = os.environ.get("FUNPAY_GOLDEN_KEY", "").strip()
    if not golden_key:
        print("ERROR: FUNPAY_GOLDEN_KEY environment variable is not set.", file=sys.stderr)
        return 1

    session = create_session(golden_key)
    home = session.get(f"{BASE_URL}/", timeout=20)
    home.raise_for_status()

    app_data = get_app_data(home.text)
    user_id = int(app_data.get("userId") or 0)
    csrf_token = app_data.get("csrf-token", "")

    if user_id == 0:
        print("ERROR: Authentication failed. Check FUNPAY_GOLDEN_KEY.", file=sys.stderr)
        return 1

    print(f"Authenticated as userId={user_id}")
    nodes = get_active_nodes(session, user_id)
    if not nodes:
        print("No active lots found on profile. Nothing to raise.")
        return 0

    print(f"Found {len(nodes)} active categories: {', '.join(nodes)}")
    for node_id in nodes:
        result = raise_node(session, node_id, csrf_token)
        print(" ->", result)
        time.sleep(1.0)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
