# Day 10 Capstone — One-Page Test Plan Template (`D10.2`)

> Complete the **[TBD — Fill during 07:00–07:30 Self-KT]** fields from `release-2` release notes and `git diff` **before running and committing prior to `R10-01`**.

---

## 1. Release Scope & Build Under Test
- **Target Build (`release-2`):** `[TBD: tag / commit SHA]`
- **Baseline Reference Build:** `[TBD: Day 9 R09-01..03 baseline commit OR fresh baseline rerun]`
- **Build & Hosting Mode:** `-c Release`, `ASPNETCORE_ENVIRONMENT=Production` (`PublicApi` + `Web`)
- **Changes Identified in Diff (`git diff baseline..release-2`):**
  1. `[TBD: Change 1 — module/endpoint, suspected risk]`
  2. `[TBD: Change 2 — module/endpoint, suspected risk]`
- **In Scope:** `eshop-api-main.jmx` API catalog/auth/order flows (`TX_01`–`TX_05`), `dotnet-counters` (`System.Runtime`, `Microsoft.AspNetCore.Hosting`, `Microsoft-AspNetCore-Server-Kestrel`), Web home page desktop Lighthouse (`n=5`), SQL Query Store / logs if latency shifts.
- **Out of Scope:** Distributed load generators (single-laptop lab), production-scale network topology, third-party payment/CDN integration.

---

## 2. Transactions at Risk (From Self-KT)
| Priority | Transaction / Page | Why At Risk | Confirming Server / Client Metric |
| :---: | :--- | :--- | :--- |
| 1 | `[TBD]` | `[TBD from release-2 diff]` | `[TBD: p95, TP queue / CPU / GC / SQL]` |
| 2 | `[TBD]` | `[TBD from release-2 diff]` | `[TBD]` |

---

## 3. Baseline Validity Decision (`SOP 7.8`)
Check every condition before reusing Day 9 baseline runs (`R09-01`–`R09-03`):
- [ ] Same hardware & OS power state (AC power, no sleep/background updates)
- [ ] Identical SQL Server database row counts (`Catalog` items count verified before run)
- [ ] Same `scripts/eshop-api-main.jmx` commit & parameters (`users=100`, `rampup=30`, `duration=300`)
- [ ] Same `Release` + `Production` configuration & app restart policy between runs
- **Decision:** `[Reuse Day 9 R09-01..03 baseline | Rerun 2 fresh baseline runs R10-base-01..02]` — *Reason:* `[TBD]`.

---

## 4. Workload Model & Run Schedule
- **Smoke Test:** `5` users, `10s` ramp, `60s` steady (`error_pct == 0%` required before main runs).
- **Load Profile (`PublicApi`):** `100` concurrent users (`30s` ramp, `300s` steady state, `skip-seconds=60`), `>= 2` full runs with fresh app restart + `dotnet-counters collect` (`R10-01`, `R10-02`).
- **Front-End (`Web`):** `5` idle desktop Lighthouse runs on `https://localhost:5001/` (`tools/lh_median.py`).
- **Thresholds & NFRs:**
  - **Regression threshold:** Derived from Day 9 baseline noise spread (`notes/day09-noise.md`) + strict non-overlap (`min(cand) > max(base)`).
  - **Errors:** `< 1.0%` per transaction (`0%` expected on functional paths).
  - **Lighthouse Desktop:** Performance score `>= 90`, `LCP <= 2,500 ms`, `CLS <= 0.1`.

---

## 5. Stop Criteria & Timeline Gates (`07:00–10:00`)
- **Abort Run Immediately If:** Error rate `>= 5%` for `> 60s`, target process crashes/exits, HTTP `5xx` burst / DB pool timeouts, load-generator CPU `>= 80%`, or dirty DB row count / wrong env.
- **Timeline Checkpoints:** `07:30` Window Start (`STARTED`) → `08:30` Mid-Run Status (`MILESTONE`) → `<= 10:00` Committed Verdict (`VERDICT` in `reports/day10-verdict.md`).
