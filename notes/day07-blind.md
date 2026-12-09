# Day 7 (D7.6) — Blind Diagnosis Challenge

## 1. Blind Assessment (Written Strictly Before Opening `blind/answer.txt`)

- **Symptom:** Severe latency spike (`~1,945 ms` p95, `2,817 ms` max) during the initial burst window (`0–15s`), followed by stabilization down to a `~517 ms` floor (`0.00%` errors) as server concurrency expanded.
- **Client Evidence (`results/blind.jtl`):** `10,932` requests, `0` errors (`0.00%`), overall `avg = 612.8 ms`, **`p95 = 1,254.4 ms`**, `max = 2,817 ms`; split by phase: **first 15s `p95 = 1,944.8 ms`** → **last 15s `p95 = 517.0 ms`**.
- **Server Evidence (`results/blind_counters.csv`):** **`ThreadPool Queue Length` spiked to `83`** (`mean 11.64`) and **`ThreadPool Thread Count` jumped from `5` to `166` threads** (`mean 129.69`), while **`CPU Usage (%)` remained `0.79%` mean (`4.04%` max)**, `GC Heap Size` stayed flat (`1.53 → 21.21 MB`), `Gen 2 GC Count = 0`, and `% Time in GC = 0.0%`.
- **Root Cause:** **Thread-pool starvation (sync-over-async blocking)** — handler threads block synchronously (e.g., `.Result` / `.Wait()`) on an ~500 ms async operation, queuing incoming work items (`83` queued) until ThreadPool hill-climbing slowly injects `166` threads to clear the backlog.
- **Question to Ask the Developer (Self-Check):** *"We observed `ThreadPool Queue Length` spike to `83` and `ThreadPool Thread Count` climb to `166` at only `0.79%` CPU while client p95 hit `1,945 ms` in the first 15s before settling at `517 ms`. Is the request handler calling `.Result`, `.Wait()`, or `GetAwaiter().GetResult()` on an async DB/service call instead of `await`ing it?"*

---

## 2. Answer Check (`blind/answer.txt`)

- **Revealed Answer (`blind/answer.txt`):** `12:17 thread-pool starvation`
- **Outcome:** **Correct (`100%` match)** — identified solely from `results/blind.jtl` (`p95 1,944.8 ms → 517.0 ms`) and `results/blind_counters.csv` (`ThreadPool Queue Length max 83`, `ThreadPool Thread Count 5 → 166`, `CPU 0.79%`).

