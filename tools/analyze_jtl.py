"""Per-transaction summary of a JMeter .jtl (CSV).

Usage:
    python tools/analyze_jtl.py results/R05-03_load_200u.jtl --skip-seconds 30 --out reports/R05-03-summary.csv
"""
import argparse
from pathlib import Path
import pandas as pd


def parse_success(series: pd.Series) -> pd.Series:
    """Normalize JTL success column whether parsed as bool or string."""
    if series.dtype == bool:
        return series
    return series.astype(str).str.strip().str.lower().eq("true")


def summarize(jtl_path: str, skip_seconds: float = 0.0) -> pd.DataFrame:
    """Compute per-label latency, throughput, and error statistics."""
    df = pd.read_csv(jtl_path)
    if df.empty:
        return pd.DataFrame(
            columns=["label", "samples", "avg_ms", "p90_ms", "p95_ms", "p99_ms", "max_ms", "throughput_per_s", "error_pct"]
        )

    df = df[df["timeStamp"] >= df["timeStamp"].min() + skip_seconds * 1000.0].copy()
    if df.empty:
        return pd.DataFrame(
            columns=["label", "samples", "avg_ms", "p90_ms", "p95_ms", "p99_ms", "max_ms", "throughput_per_s", "error_pct"]
        )

    df["_ok"] = parse_success(df["success"])
    rows = []
    for label, g in df.groupby("label", sort=True):
        samples = len(g)
        first_start = g["timeStamp"].min()
        last_end = (g["timeStamp"] + g["elapsed"]).max()
        span_s = max((last_end - first_start) / 1000.0, 0.001)
        errors = int((~g["_ok"]).sum())
        rows.append({
            "label": label,
            "samples": samples,
            "avg_ms": round(float(g["elapsed"].mean()), 2),
            "p90_ms": round(float(g["elapsed"].quantile(0.90)), 2),
            "p95_ms": round(float(g["elapsed"].quantile(0.95)), 2),
            "p99_ms": round(float(g["elapsed"].quantile(0.99)), 2),
            "max_ms": round(float(g["elapsed"].max()), 2),
            "throughput_per_s": round(samples / span_s, 2),
            "error_pct": round((errors / samples) * 100.0, 2),
        })
    return pd.DataFrame(rows)


def main() -> None:
    p = argparse.ArgumentParser(description="Analyze a JMeter .jtl CSV file per transaction label.")
    p.add_argument("jtl", help="Path to the JMeter .jtl CSV file")
    p.add_argument("--skip-seconds", type=float, default=0.0, help="Drop the initial ramp-up seconds")
    p.add_argument("--out", help="Optional output CSV file path (e.g. reports/run-summary.csv)")
    p.add_argument("--max-p95", type=float, help="Exit 1 if any p95 (ms) is above this; used in CI")
    a = p.parse_args()

    summary = summarize(a.jtl, a.skip_seconds)
    print(summary.to_string(index=False))
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        summary.to_csv(a.out, index=False)

    if a.max_p95 is not None and not summary.empty:
        breached = summary[summary["p95_ms"] > a.max_p95]
        if not breached.empty:
            labels = ", ".join(f"{r['label']} ({r['p95_ms']} ms)" for _, r in breached.iterrows())
            raise SystemExit(f"p95 gate failed (max {a.max_p95} ms): {labels}")


if __name__ == "__main__":
    main()
