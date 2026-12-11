"""Median Lighthouse metrics per page and device. Usage: python tools/lh_median.py lighthouse/runs"""
import json, statistics, sys
from collections import defaultdict
from pathlib import Path

AUDITS = {
    "LCP_ms": "largest-contentful-paint",
    "TBT_ms": "total-blocking-time",
    "CLS": "cumulative-layout-shift",
    "FCP_ms": "first-contentful-paint",
    "SI_ms": "speed-index",
}
runs = defaultdict(list)
for f in sorted(Path(sys.argv[1]).glob("*.report.json")):
    key = f.name.removesuffix(".report.json").rsplit("-", 1)[0]  # e.g. home-desktop
    r = json.loads(f.read_text(encoding="utf-8"))
    row = {k: r["audits"][audit]["numericValue"] for k, audit in AUDITS.items()}
    lcp_item = r["audits"].get("lcp-breakdown-insight") or r["audits"].get("largest-contentful-paint-element") or {}
    # Capture TTFB directly from server-response-time / network-rtt / lcp-breakdown-insight if present
    ttfb = r["audits"].get("server-response-time", {}).get("numericValue")
    if ttfb is not None:
        row["TTFB_ms"] = ttfb
    row["score"] = round(r["categories"]["performance"]["score"] * 100)
    runs[key].append(row)

for key, rows in sorted(runs.items()):
    med = {k: round(statistics.median(x[k] for x in rows if k in x), 3) for k in rows[0]}
    print(f"{key} (n={len(rows)}): {med}")
