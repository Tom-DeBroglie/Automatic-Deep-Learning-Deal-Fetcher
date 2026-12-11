"""Send a completed daily Zhihu brief via PushPlus. No model/API credentials required."""
import argparse
import datetime
import json
import os
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
API_URL = "https://www.pushplus.plus/send"
LIMIT = 18000

def send(path, dry_run=False):
    path = Path(path).resolve()
    if path.parent != ROOT / "reports" or not re.fullmatch(r"\d{4}-\d{2}-\d{2}\.md", path.name):
        raise ValueError("Expected zhihu_brief/reports/YYYY-MM-DD.md")
    datetime.date.fromisoformat(path.stem)
    content = path.read_text(encoding="utf-8").strip()
    if not content:
        raise ValueError("Empty report; refusing to send.")
    if len(content) > LIMIT:
        raise ValueError(f"Report has {len(content)} characters; shorten below {LIMIT} before sending.")
    title = f"知乎热点深度晨报｜{path.stem}"
    if dry_run:
        print(f"Validated {path.name}: {len(content)} characters; no message sent.")
        return
    token = os.environ.get("PUSHPLUS_TOKEN", "").strip()
    if not token:
        raise RuntimeError("Missing repository secret PUSHPLUS_TOKEN")
    payload = json.dumps({"token": token, "title": title, "content": content,
                          "template": "markdown", "channel": "wechat"},
                         ensure_ascii=False).encode("utf-8")
    request = Request(API_URL, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(request, timeout=45) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise RuntimeError(f"PushPlus HTTP error {exc.code}; delivery not confirmed.") from None
    except (URLError, TimeoutError, ValueError):
        raise RuntimeError("PushPlus connection or response failed; delivery not confirmed. Check before retrying.") from None
    if str(result.get("code")) != "200":
        code = str(result.get("code", "unknown"))
        raise RuntimeError(f"PushPlus rejected request (code={code}); delivery not confirmed.")
    print(f"PushPlus accepted {path.name}. Actual WeChat delivery is not independently confirmed.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("report")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        send(args.report, args.dry_run)
    except Exception as exc:
        sys.exit(str(exc))
