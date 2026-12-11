# Release-Window Performance Runbook (`D9.7` — SOP 7.6 & 7.11)

This runbook governs the `07:00–15:30` release-window test execution so runs start cleanly, stay comparable run-to-run, stop immediately on critical failure, and produce an evidence-backed verdict by `10:00`.

---

## 1. Escalation Contacts & Communication Cadence

| Role | When to Page / Contact | Channel / Artefact |
| :--- | :--- | :--- |
| **Performance Tester (Self)** | Runs execution, counters, triage, status updates | `reports/day10-status.md`, `reports/run-log.md` |
| **Dev Lead** | High/blocking stop criteria, suspected regression, code/SQL triage, missing KT answers | Written escalation message + timeline/log snippet |
| **Release Manager** | Window start (`07:30`), mid-run milestone (`08:30`), Stop event, Verdict (`10:00`) | Status blocks in `reports/day10-status.md` |

- **Status updates required at:** `07:30` (STARTED), `08:30` (MILESTONE), any threshold breach (STOPPED), and `<= 10:00` (VERDICT).

---

## 2. Pre-Checks (07:00–07:30)

1. **Code & Release Diff Inspection (Self-KT):**
   - Check git branch/tag (`baseline` vs `candidate` / `release-2`), read release notes, run `git diff` to populate `notes/day09-kt-questions.md` answers & risk predictions.
2. **Process & Disk Hygiene:**
   - Ensure no stale `dotnet`, `jmeter` (`java`), or `chrome` background processes are holding ports or consuming CPU.
   - Verify free disk space (`>= 5 GB`) and clean output directories (`results/`, `logs/`).
3. **Database Parity & Telemetry:**
   - Confirm SQL Server target database matches baseline row counts (`Catalog` items count verified before Run 1; `tearDown` resets test-created items cleanly).
   - Verify Query Store is `ON` on the test catalog DB (`ALTER DATABASE <db> SET QUERY_STORE = ON;`) and `Logging__LogLevel__Microsoft.EntityFrameworkCore.Database.Command` is at intended level (default `Warning` during throughput/p95 comparison runs unless diagnosing SQL).
4. **Build Configuration Parity:**
   - Publish both **PublicApi** and **Web** in `-c Release` and launch with `ASPNETCORE_ENVIRONMENT=Production`.
   - Record build tag/commit hash and environment specs in `reports/run-log.md`.

---

## 3. Smoke Test Gate (07:30–07:45)

Run a 60-second, 5-user sanity check before investing time in full runs:

```powershell
# Start PublicApi (Release / Production) on known port and capture PID
dotnet publish apps/eShopOnWeb/src/PublicApi -c Release -o publish/PublicApi
$api = Start-Process -FilePath "dotnet" -ArgumentList "publish/PublicApi/PublicApi.dll" -PassThru -RedirectStandardOutput "logs/smoke-api.log" -RedirectStandardError "logs/smoke-api.err.log"

# Verify health / swagger / catalog response, then run 5-user smoke
jmeter -n -t scripts/eshop-api-main.jmx -Jhost=localhost -Jport=5200 -Jusers=5 -Jrampup=10 -Jduration=60 -l results/smoke.jtl
python tools/analyze_jtl.py results/smoke.jtl --skip-seconds 10
```

- **Smoke Pass Criteria:** `error_pct == 0%` (or `< 1%` with zero `5xx`), `tearDown` removes created catalog items cleanly, logs show zero startup/pool exceptions.

---

## 4. Comparison Execution Commands (Baseline vs Release)

> **Validity Rule (SOP 7.8):** Identical load generator machine, script version, `users`, `rampup`, `duration`, `Release/Production` build mode, seeded DB state, and full app restart + warm cache/JIT symmetry between every single run. Never merge raw JTLs to average p95s — compare per-run p95 medians with `tools/compare_runs.py`.

### Back-End API Load Runs (Repeat per run `R10-01..N`)

```powershell
# 1. Start app in Release / Production and record PID
$env:ASPNETCORE_ENVIRONMENT = "Production"
$api = Start-Process -FilePath "dotnet" -ArgumentList "publish/PublicApi/PublicApi.dll --urls http://localhost:5200" -PassThru -RedirectStandardOutput "logs/R10-01.log" -RedirectStandardError "logs/R10-01.err.log"

# 2. Warm-up sanity request, then attach dotnet-counters (1s interval)
Start-Job -ScriptBlock { param($pidArg) dotnet-counters collect -p $pidArg --format csv -o reports/R10-01-counters.csv } -ArgumentList $api.Id

# 3. Execute JMeter test (100 users, 30s ramp, 300s duration)
jmeter -n -t scripts/eshop-api-main.jmx -Jhost=localhost -Jport=5200 -Jusers=100 -Jrampup=30 -Jduration=300 -l results/R10-01.jtl

# 4. Stop counters cleanly, wait for exit, then stop PublicApi before next run
Stop-Process -Id $api.Id -Force
```

### Front-End Web Lighthouse Runs (Desktop x5 per build, idle machine)

```powershell
# Start Web in Release / Production on known port (no concurrent JMeter load!)
1..5 | ForEach-Object {
  lighthouse http://localhost:5001/ --only-categories=performance --preset=desktop --output=json --output=html --output-path="lighthouse/runs/rel2-desktop-$_" --chrome-flags="--headless=new"
}
python tools/lh_median.py lighthouse/runs
```

### Analysis & Timeline Generation

```powershell
python tools/analyze_jtl.py results/R10-01.jtl --skip-seconds 60 --out reports/R10-01-summary.csv
python tools/compare_runs.py --baseline results/R09-01.jtl results/R09-02.jtl results/R09-03.jtl `
  --candidate results/R10-01.jtl results/R10-02.jtl `
  --base-counters reports/R09-01-counters.csv reports/R09-02-counters.csv reports/R09-03-counters.csv `
  --cand-counters reports/R10-01-counters.csv reports/R10-02-counters.csv `
  --skip-seconds 60 --threshold-pct <noise_threshold> --out reports/day10-comparison.csv
python tools/timeline.py results/R10-01.jtl reports/R10-01-counters.csv --out reports/day10-timeline.png
```

---

## 5. Stop Criteria (Abort Run Immediately When Any Occurs)

| Condition | Threshold | Immediate Action |
| :--- | :--- | :--- |
| **Sustained HTTP Errors** | Error rate `>= 5%` for `> 60 s`, or widespread `500/503` responses | Stop JMeter (`StopTestNow` / Ctrl+C), preserve `.jtl`, counters, and logs |
| **Application Crash / Unresponsive** | Target PID exits or health check times out `> 30 s` | Capture exit code + tail of stderr/stdout log + Windows Event Log |
| **Load Generator Saturation** | JMeter/Java CPU `>= 80%` sustained or JVM heap stalls | Abort run as invalid; reduce generator load or check background processes |
| **Wrong Target / Dirty Data** | Wrong port/build, DB not restored, or `tearDown` failed | Halt immediately, restore clean state, invalidate run ID |
| **Latency Blow-Up** | Steady-state p95 `> 3x` NFR with rising request queue / connection pool timeouts | Stop once 2 minutes of diagnostic telemetry + `dotnet-dump`/`dotnet-trace` (if needed) are captured |

---

## 6. Post-Checks (After Each Run & Before Verdict)

1. Verify row count in `Catalog` database matches pre-run baseline (`tearDown` succeeded).
2. Confirm both `.jtl` and `-counters.csv` cover the entire run window and contain zero truncated trailing lines.
3. Log Run ID, command, user count, duration, p95, error %, avg CPU, max TP queue, max GC heap in `reports/run-log.md`.
4. Commit status/report artifacts cleanly (never commit `.jtl`, `.log`, binaries, or secrets).

---

## 7. Self-Check Walkthrough: "At 08:40 the error rate jumps to 12%. Walk through your next 10 minutes."

1. **Minutes 0–1 (Stop & Preserve Evidence):** Stop the active JMeter run per stop criteria (`>= 5%` sustained error rate) so queues don't corrupt remaining telemetry, while keeping the app logs and `dotnet-counters` snapshot intact before killing the app process.
2. **Minutes 1–3 (Triage Error Layer — Script vs App vs Data):** Run `analyze_jtl.py` or inspect the failed error samples in the `.jtl` (`responseCode`, `responseMessage`) to identify which transactions failed (`401` token/expiry? `404` missing seeded ID? `500` DB/pool exception? `Connection refused` crash?). Check `logs/` for exception stack traces (`TimeoutException` / `SqlException`) and check `dotnet-counters` (CPU, TP queue, exceptions/sec).
3. **Minutes 3–6 (Verify Environment & Generator):** Confirm SQL Server is reachable, `PublicApi` PID didn't restart, generator CPU remained `< 80%`, and database disk/space is healthy. If it is a real application failure (e.g. `500` timeouts), capture a quick Query Store / `dotnet-counters` summary and revert/isolate root cause.
4. **Minutes 6–10 (Communicate & Decide):** Post a `[PERF] <release> — STOPPED — 08:40` status block in `reports/day10-status.md` stating affected transactions, error %, observed HTTP status/log error, and exact next action (e.g., escalate to Dev Lead with error snippet, fix data/script issue if test-env fault, or execute clean rerun once resolved).
