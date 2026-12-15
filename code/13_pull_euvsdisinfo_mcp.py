"""Pull EUvsDisinfo cases through the official MCP server (mcp.euvsd.info).

The `cases` tool returns all cases, newest first, in pages of up to 100
(arguments: limit, offset). Each case has id, title, claim, fact, date (Unix
timestamp), keywords, countries, linksToDisinformation and url. Access needs an
API key from the EUvsDisinfo team.

The script pages back from the newest case until the oldest case on a page is
older than --stop (default 2025-01-01, so that January to June 2025 overlaps the
Hugging Face copy and can be used to check that the fields match). It saves each
raw page unchanged, then writes one JSON-lines file of all cases.

Blinding (pre-registration, section 2.3): the script prints only counts, the
date range and file hashes. It never prints case content, countries or tags.

The API key is read from the environment variable EUVSD_KEY, or else from
~/.config/euvsdisinfo/key. It is sent in the X-API-Key header, never in a URL,
and never written to disk by this script.

Usage: python -I 13_pull_euvsdisinfo_mcp.py <out_dir> [--stop YYYY-MM-DD]
Writes <out_dir>/pages/page_NNNN.json, <out_dir>/cases.jsonl, <out_dir>/MANIFEST.txt
"""
import datetime as dt
import hashlib
import json
import os
import sys
import time
import urllib.request
import uuid
from pathlib import Path

URL = "https://mcp.euvsd.info/mcp"
LIMIT = 100


def api_key():
    k = os.environ.get("EUVSD_KEY")
    if not k:
        p = Path.home() / ".config/euvsdisinfo/key"
        k = p.read_text().strip() if p.exists() else None
    if not k:
        sys.exit("no API key: set EUVSD_KEY or write it to ~/.config/euvsdisinfo/key")
    return k


def call(key, offset, tries=4):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                       "params": {"name": "cases", "arguments": {"limit": LIMIT, "offset": offset}}}).encode()
    req = urllib.request.Request(URL, data=body, method="POST", headers={
        "Content-Type": "application/json", "Accept": "application/json, text/event-stream",
        "X-API-Key": key, "mcp-session-id": str(uuid.uuid4())})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read().decode()
            break
        except Exception as e:  # network or 5xx: back off and retry
            if i == tries - 1:
                raise
            print(f"offset {offset}: {type(e).__name__}, retry {i + 1}", flush=True)
            time.sleep(5 * (i + 1))
    # Streamable HTTP may answer with plain JSON or with SSE "data:" lines
    lines = [l[5:].strip() for l in raw.splitlines() if l.startswith("data:")]
    msg = json.loads(lines[-1] if lines else raw)
    if "error" in msg:
        sys.exit(f"offset {offset}: JSON-RPC error {msg['error'].get('code')}: {msg['error'].get('message')}")
    return raw, msg


def cases_from(msg):
    """Extract the list of cases from a tools/call result."""
    res = msg["result"]
    if res.get("isError"):
        sys.exit("tool error (message not printed; see the saved page)")
    if "structuredContent" in res:
        sc = res["structuredContent"]
        return sc if isinstance(sc, list) else sc.get("cases") or sc.get("items") or []
    out = []
    for c in res.get("content", []):
        if c.get("type") == "text":
            v = json.loads(c["text"])
            out.extend(v if isinstance(v, list) else v.get("cases") or v.get("items") or [])
    return out


def day(ts):
    return dt.datetime.fromtimestamp(int(ts), dt.timezone.utc).date()


def main():
    out = Path(sys.argv[1])
    stop = dt.date.fromisoformat(sys.argv[sys.argv.index("--stop") + 1]) if "--stop" in sys.argv else dt.date(2025, 1, 1)
    (out / "pages").mkdir(parents=True, exist_ok=True)
    key = api_key()
    allc, offset, page = [], 0, 0
    while True:
        raw, msg = call(key, offset)
        (out / f"pages/page_{page:04d}.json").write_text(raw)
        cs = cases_from(msg)
        if not cs:
            break
        allc.extend(cs)
        oldest = min(day(c["date"]) for c in cs)
        print(f"page {page}: {len(cs)} cases, oldest {oldest}", flush=True)
        if oldest < stop:
            break
        offset += LIMIT
        page += 1
        time.sleep(1)
    ids = [c.get("id") for c in allc]
    with open(out / "cases.jsonl", "w") as f:
        for c in allc:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    sha = hashlib.sha256((out / "cases.jsonl").read_bytes()).hexdigest()
    days = [day(c["date"]) for c in allc]
    manifest = (f"pulled_utc: {dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')}\n"
                f"source: {URL} (tool: cases, limit {LIMIT})\n"
                f"pages: {page + 1}\ncases: {len(allc)}\ndistinct_ids: {len(set(ids))}\n"
                f"date_min: {min(days)}\ndate_max: {max(days)}\n"
                f"cases_jsonl_sha256: {sha}\n")
    (out / "MANIFEST.txt").write_text(manifest)
    print(manifest)


if __name__ == "__main__":
    main()
