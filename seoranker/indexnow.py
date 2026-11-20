"""IndexNow: tell Bing, Yandex, Naver, Seznam and Yep that URLs changed. Google does not
use IndexNow. The key file must already be live at https://<host>/<key>.txt."""
from __future__ import annotations

import json
import urllib.error
import urllib.request

ENDPOINT = "https://api.indexnow.org/indexnow"


def submit(host: str, key: str, urls: list, dry_run: bool = True) -> dict:
    payload = {"host": host, "key": key, "keyLocation": f"https://{host}/{key}.txt", "urlList": urls[:10000]}
    foreign = [u for u in urls if f"//{host}" not in u]
    if foreign:
        return {"sent": False, "error": f"{len(foreign)} URL(s) are not on {host}", "examples": foreign[:3]}
    if dry_run:
        return {"sent": False, "dry_run": True, "would_send": payload, "note": "add --send to submit"}
    req = urllib.request.Request(ENDPOINT, data=json.dumps(payload).encode(), method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return {"sent": True, "status": resp.status, "urls": len(payload["urlList"])}
    except urllib.error.HTTPError as exc:
        return {"sent": False, "status": exc.code, "error": exc.reason}
