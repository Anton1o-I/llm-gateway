"""Create the monthly limit and one key per app. Safe to run again.

    python3 setup_keys.py              # $20 a month
    python3 setup_keys.py --limit 30   # change the limit

Prints NAME=key for each key it creates. LiteLLM can't show a key again later.
"""

from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

BASE_URL = os.environ.get("LITELLM_BASE_URL", "http://localhost:4000")
TEAM = "homelab"
APPS = ("alfred", "codegen-mcp")
READER = "spend-reader"
READER_ROUTES = ["/team/info", "/team/daily/activity"]


def master_key() -> str:
    for line in (Path(__file__).parent / ".env").read_text().splitlines():
        if line.startswith("LITELLM_MASTER_KEY="):
            return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit("LITELLM_MASTER_KEY is not in .env")


def call(path: str, body: dict[str, Any] | None = None) -> Any:
    request = urllib.request.Request(
        BASE_URL + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {master_key()}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def exists(path: str) -> bool:
    try:
        call(path)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False
        raise
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--limit", type=float, help="US dollars per calendar month")
    limit = parser.parse_args().limit

    if not exists(f"/team/info?team_id={TEAM}"):
        budget = {"max_budget": limit or 20.0, "budget_duration": "1mo"}
        call("/team/new", {"team_id": TEAM, "team_alias": TEAM, **budget})
    elif limit:
        call("/team/update", {"team_id": TEAM, "max_budget": limit})

    keys = call("/key/list?return_full_object=true&size=100")["keys"]
    taken = {k["key_alias"] for k in keys}
    for app in APPS:
        if app not in taken:
            print(f"{app}={call('/key/generate', {'key_alias': app, 'team_id': TEAM})['key']}")
    if READER not in taken:
        # Outside the team, so it can still read spend once the limit is reached.
        role = {"user_role": "proxy_admin_viewer", "auto_create_key": False}
        if not exists(f"/user/info?user_id={READER}"):
            call("/user/new", {"user_id": READER, **role})
        scope = {"user_id": READER, "allowed_routes": READER_ROUTES}
        print(f"{READER}={call('/key/generate', {'key_alias': READER, **scope})['key']}")


if __name__ == "__main__":
    main()
