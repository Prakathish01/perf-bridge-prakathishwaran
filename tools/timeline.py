"""Align JMeter client latency (10s-window p95) with dotnet-counters metrics on one timeline.

Usage:
    python tools/timeline.py --jtl results/R07-02_pool5_100u.jtl --counters reports/day07-pool-counters.csv --out reports/day07-timeline.png --title "D7.4 SQL Connection Pool Exhaustion (Max Pool Size=5, 100u)"
"""
import argparse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def load_jtl_10s(jtl_path: str):
    """Return 10s-window client p95 latency, error rate %, and origin epoch (ms)."""
    df = pd.read_csv(jtl_path)
    df["_ok"] = df["success"].astype(str).str.lower().eq("true")
    # Exclude aggregate TransactionController rows when HTTP sampler rows exist so samples are not double-counted
    if (~df["label"].astype(str).str.startswith("TX_")).any():
        df = df[~df["label"].astype(str).str.startswith("TX_")].copy()

    t0_ms = float(df["timeStamp"].min())
    df["sec"] = (df["timeStamp"] - t0_ms) / 1000.0
    df["bucket_s"] = (df["sec"] // 10) * 10 + 5  # midpoint of 10s bin

    grp = df.groupby("bucket_s", as_index=False).agg(
        p95_ms=("elapsed", lambda s: float(s.quantile(0.95))),
        samples=("elapsed", "count"),
        err_pct=("_ok", lambda s: float((~s).mean() * 100.0)),
    )
    t0_dt = pd.to_datetime(t0_ms, unit="ms", utc=True).tz_convert("Asia/Kolkata").tz_localize(None)
    return grp, t0_dt


def pick_counter_series(piv: pd.DataFrame, candidates):
    """Find first matching counter column (exact or prefix)."""
    for cand in candidates:
        if cand in piv.columns:
            return piv[cand].dropna()
        matches = [c for c in piv.columns if str(c).lower().startswith(cand.lower())]
        if matches:
            return piv[matches[0]].dropna()
    return pd.Series(dtype=float)


def load_counters(csv_path: str, origin_dt: pd.Timestamp):
    """Load CPU %, GC heap size (MB), and ThreadPool queue length aligned to origin_dt."""
    c = pd.read_csv(csv_path)
    c["dt"] = pd.to_datetime(c["Timestamp"], errors="coerce")
    c["sec"] = (c["dt"] - origin_dt).dt.total_seconds()
    piv = c.pivot_table(index="sec", columns="Counter Name", values="Mean/Increment", aggfunc="mean").sort_index()

    cpu = pick_counter_series(piv, ["cpu-usage", "cpu usage (%)"])
    if cpu.empty:
        # Fallback for .NET Meter cpu time + cpu count
        uc = pick_counter_series(piv, ["dotnet.process.cpu.time (s / 2 sec)[cpu.mode=user]"])
        sc = pick_counter_series(piv, ["dotnet.process.cpu.time (s / 2 sec)[cpu.mode=system]"])
        cores = pick_counter_series(piv, ["dotnet.process.cpu.count ({cpu})"])
        n_cores = float(cores.iloc[0]) if not cores.empty else 1.0
        if not uc.empty:
            cpu = ((uc.add(sc, fill_value=0)) / (2.0 * n_cores)) * 100.0

    heap = pick_counter_series(piv, ["gc-heap-size", "gc heap size (mb)"])
    if heap.empty:
        committed = pick_counter_series(piv, ["dotnet.gc.last_collection.memory.committed_size (by)"])
        if not committed.empty:
            heap = committed / (1024.0 * 1024.0)

    tp_q = pick_counter_series(piv, ["threadpool-queue-length", "threadpool queue length", "dotnet.thread_pool.queue.length"])
    exc = pick_counter_series(piv, ["exception-count", "exception count"])
    return cpu, heap, tp_q, exc


def main():
    parser = argparse.ArgumentParser(description="Plot 10s-window JTL p95 alongside dotnet-counters metrics.")
    parser.add_argument("--jtl", required=True, help="Path to JMeter .jtl file")
    parser.add_argument("--counters", required=True, help="Path to dotnet-counters CSV file")
    parser.add_argument("--out", default="reports/day07-timeline.png", help="Output PNG path")
    parser.add_argument("--title", default="Client p95 vs Server Runtime Counters", help="Chart title")
    args = parser.parse_args()

    jtl_10s, t0_dt = load_jtl_10s(args.jtl)
    cpu, heap, tp_q, exc = load_counters(args.counters, t0_dt)

    # Keep counter window tight around test execution (-5s to max_sec + 5s)
    max_s = float(jtl_10s["bucket_s"].max() + 10)
    cpu = cpu[(cpu.index >= -5) & (cpu.index <= max_s)]
    heap = heap[(heap.index >= -5) & (heap.index <= max_s)]
    tp_q = tp_q[(tp_q.index >= -5) & (tp_q.index <= max_s)]

    fig, axes = plt.subplots(4, 1, figsize=(10.5, 8.6), sharex=True)
    fig.suptitle(args.title, fontsize=12.5, fontweight="bold", y=0.98)

    # 1. Client p95 Latency & Error %
    ax = axes[0]
    ax.plot(jtl_10s["bucket_s"], jtl_10s["p95_ms"], marker="o", linewidth=2.0, color="#B91C1C", label="Client p95 (10s window)")
    ax.set_ylabel("p95 Latency (ms)", color="#B91C1C", fontweight="bold")
    ax.tick_params(axis="y", labelcolor="#B91C1C")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax_e = ax.twinx()
    ax_e.bar(jtl_10s["bucket_s"], jtl_10s["err_pct"], width=6.0, alpha=0.28, color="#F59E0B", label="Error %")
    ax_e.set_ylabel("Error %", color="#B45309")
    ax_e.set_ylim(0, max(100.0, float(jtl_10s["err_pct"].max()) * 1.15))
    peak_row = jtl_10s.loc[jtl_10s["p95_ms"].idxmax()]
    leg_loc = "upper right" if peak_row["bucket_s"] < max_s * 0.45 else "upper left"
    px_off = -130 if peak_row["bucket_s"] > max_s * 0.78 else 8
    ax.annotate(f"Peak p95: {peak_row['p95_ms']:.0f} ms @ {peak_row['bucket_s']:.0f}s",
                xy=(peak_row["bucket_s"], peak_row["p95_ms"]), xytext=(px_off, -14), textcoords="offset points",
                fontsize=8.2, color="#991B1B", fontweight="bold")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax_e.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc=leg_loc, fontsize=8.2)

    # 2. CPU %
    ax = axes[1]
    if not cpu.empty:
        ax.plot(cpu.index, cpu.values, linewidth=1.8, color="#0F766E", label="Process CPU Usage (%)")
        cpu_loc = "upper right" if cpu.idxmax() < max_s * 0.45 else "upper left"
        ax.annotate(f"Max CPU: {cpu.max():.1f}%", xy=(cpu.idxmax(), cpu.max()), xytext=(8, -12),
                    textcoords="offset points", fontsize=8.2, color="#0F766E", fontweight="bold")
        ax.legend(loc=cpu_loc, fontsize=8.2)
    else:
        ax.legend(loc="upper left", fontsize=8.2)
    ax.set_ylabel("CPU (%)", color="#0F766E", fontweight="bold")
    ax.grid(True, linestyle="--", alpha=0.35)

    # 3. GC Heap Size (MB)
    ax = axes[2]
    if not heap.empty:
        ax.plot(heap.index, heap.values, linewidth=1.8, color="#2563EB", label="GC Heap Size (MB)")
        heap_loc = "upper right" if heap.idxmax() < max_s * 0.45 else "upper left"
        hx_off = -105 if heap.idxmax() > max_s * 0.80 else 8
        ax.annotate(f"Peak Heap: {heap.max():.1f} MB", xy=(heap.idxmax(), heap.max()), xytext=(hx_off, -12),
                    textcoords="offset points", fontsize=8.2, color="#1D4ED8", fontweight="bold")
        ax.legend(loc=heap_loc, fontsize=8.2)
    else:
        ax.legend(loc="upper left", fontsize=8.2)
    ax.set_ylabel("GC Heap (MB)", color="#2563EB", fontweight="bold")
    ax.grid(True, linestyle="--", alpha=0.35)

    # 4. ThreadPool Queue Length (plus exception count annotation if significant)
    ax = axes[3]
    tp_loc = "upper left"
    if not tp_q.empty:
        ax.plot(tp_q.index, tp_q.values, linewidth=1.8, color="#7C3AED", label="ThreadPool Queue Length")
        if tp_q.max() > 0:
            tp_loc = "upper right" if tp_q.idxmax() < max_s * 0.45 else "upper left"
            ax.annotate(f"Max Queue: {tp_q.max():.0f}", xy=(tp_q.idxmax(), tp_q.max()), xytext=(8, -12),
                        textcoords="offset points", fontsize=8.2, color="#6D28D9", fontweight="bold")
    if not exc.empty and exc.max() > 0:
        ax_x = ax.twinx()
        exc_w = exc[(exc.index >= -5) & (exc.index <= max_s)]
        if not exc_w.empty and exc_w.idxmax() < max_s * 0.45:
            tp_loc = "upper right"
        ax_x.plot(exc_w.index, exc_w.values, linewidth=1.4, linestyle="--", color="#DC2626", label="Exceptions / interval")
        ax_x.set_ylabel("Exceptions", color="#DC2626")
        h1, l1 = ax.get_legend_handles_labels()
        h2, l2 = ax_x.get_legend_handles_labels()
        ax.legend(h1 + h2, l1 + l2, loc=tp_loc, fontsize=8.2)
    else:
        ax.legend(loc=tp_loc, fontsize=8.2)
    ax.set_ylabel("TP Queue Len", color="#7C3AED", fontweight="bold")
    ax.set_xlabel("Elapsed Test Time (seconds from first JTL sample)", fontweight="bold")
    ax.set_xlim(0, max_s)
    ax.grid(True, linestyle="--", alpha=0.35)

    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(args.out, dpi=150)
    print(f"Saved timeline chart: {args.out}")


if __name__ == "__main__":
    main()
