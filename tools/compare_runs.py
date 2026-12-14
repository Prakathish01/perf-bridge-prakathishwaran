"""Compare baseline and candidate runs per transaction (plus optional server counter CSVs).

Usage:
    python tools/compare_runs.py \
      --baseline results/R09-01.jtl results/R09-02.jtl results/R09-03.jtl \
      --candidate results/R09-04.jtl results/R09-05.jtl results/R09-06.jtl \
      --threshold-pct 5
"""
import argparse
import pandas as pd


def p95_by_label(path: str, skip_s: float) -> pd.Series:
    """Compute steady-state empirical p95 per transaction label for one JTL file."""
    df = pd.read_csv(path)
    df = df[df["timeStamp"] >= df["timeStamp"].min() + skip_s * 1000.0]
    return df.groupby("label")["elapsed"].quantile(0.95)


def pick_col(piv: pd.DataFrame, candidates) -> pd.Series:
    for cand in candidates:
        if cand in piv.columns:
            return piv[cand].dropna()
        matches = [c for c in piv.columns if str(c).lower().startswith(cand.lower())]
        if matches:
            return piv[matches[0]].dropna()
    return pd.Series(dtype=float)


def summarize_counters(paths):
    """Aggregate average CPU %, max ThreadPool queue length, and max GC heap (MB) across counter CSVs."""
    cpus, queues, heaps = [], [], []
    for p in paths:
        c = pd.read_csv(p)
        sr = c[c["Provider"].astype(str).str.contains("System.Runtime", na=False)]
        piv = sr.pivot_table(index="Timestamp", columns="Counter Name", values="Mean/Increment", aggfunc="mean")
        cpu = pick_col(piv, ["cpu-usage", "cpu usage (%)"])
        if cpu.empty:
            uc = pick_col(piv, ["dotnet.process.cpu.time (s / 2 sec)[cpu.mode=user]"])
            sc = pick_col(piv, ["dotnet.process.cpu.time (s / 2 sec)[cpu.mode=system]"])
            cores = pick_col(piv, ["dotnet.process.cpu.count ({cpu})"])
            n_cores = float(cores.iloc[0]) if not cores.empty else 1.0
            if not uc.empty:
                cpu = ((uc.add(sc, fill_value=0)) / (2.0 * n_cores)) * 100.0
        if not cpu.empty:
            cpus.append(float(cpu.mean()))

        q = pick_col(piv, ["threadpool-queue-length", "threadpool queue length", "dotnet.thread_pool.queue.length"])
        if not q.empty:
            queues.append(float(q.max()))

        h = pick_col(piv, ["gc-heap-size", "gc heap size (mb)"])
        if h.empty:
            committed = pick_col(piv, ["dotnet.gc.last_collection.memory.committed_size (by)"])
            if not committed.empty:
                h = committed / (1024.0 * 1024.0)
        if not h.empty:
            heaps.append(float(h.max()))
    return {
        "avg_cpu_pct": round(sum(cpus) / len(cpus), 2) if cpus else None,
        "max_tp_queue": round(max(queues), 1) if queues else None,
        "max_gc_heap_mb": round(max(heaps), 1) if heaps else None,
    }


def main():
    p = argparse.ArgumentParser(description="Compare baseline vs candidate p95s and server counters.")
    p.add_argument("--baseline", nargs="+", required=True, help="Baseline .jtl files")
    p.add_argument("--candidate", nargs="+", required=True, help="Candidate .jtl files")
    p.add_argument("--base-counters", nargs="*", default=[], help="Optional baseline dotnet-counters CSV files")
    p.add_argument("--cand-counters", nargs="*", default=[], help="Optional candidate dotnet-counters CSV files")
    p.add_argument("--skip-seconds", type=float, default=60.0)
    p.add_argument("--threshold-pct", type=float, required=True, help="Real-regression threshold (%%) from noise analysis")
    p.add_argument("--out", default="reports/day09-comparison.csv")
    a = p.parse_args()

    base_cols = [f"base_{i+1}" for i in range(len(a.baseline))]
    cand_cols = [f"cand_{i+1}" for i in range(len(a.candidate))]
    base = pd.concat({col: p95_by_label(f, a.skip_seconds) for col, f in zip(base_cols, a.baseline)}, axis=1)
    cand = pd.concat({col: p95_by_label(f, a.skip_seconds) for col, f in zip(cand_cols, a.candidate)}, axis=1)
    t = base.join(cand, how="outer")

    t["base_median"] = t[base_cols].median(axis=1)
    t["cand_median"] = t[cand_cols].median(axis=1)
    t["change_pct"] = (t["cand_median"] - t["base_median"]) / t["base_median"] * 100.0
    t["base_spread_pct"] = (t[base_cols].max(axis=1) - t[base_cols].min(axis=1)) / t["base_median"] * 100.0
    t["regression"] = (t["change_pct"] > a.threshold_pct) & (t[cand_cols].min(axis=1) > t[base_cols].max(axis=1))

    print("=== Per-Transaction p95 Comparison (ms) ===")
    print(t.round(1).to_string())
    t.round(1).to_csv(a.out)

    if a.base_counters or a.cand_counters:
        b_srv = summarize_counters(a.base_counters) if a.base_counters else {}
        c_srv = summarize_counters(a.cand_counters) if a.cand_counters else {}
        print("\n=== Server Counters Summary per Build ===")
        print(f"Baseline : {b_srv}")
        print(f"Candidate: {c_srv}")


if __name__ == "__main__":
    main()
