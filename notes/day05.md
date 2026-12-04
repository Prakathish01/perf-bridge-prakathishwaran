# Day 05 Summary - Workload Modelling, CLI Runs, HTML Dashboard & Week 1 Challenge

## 1. What I tested

- **D5.0 Speed-Script Warm-Up 2** (`scripts/warmup-02.jmx`): Built from scratch against `Conduit` (`http://127.0.0.1:5055`) registering unique users, creating an article, looping 3 comments, listing comments, deleting 1 comment, and deleting the article (`5` users).
- **D5.1 App Prep & 1,000-Item Catalog Seed** (`notes/day05-app-prep.md`): Published `eShopOnWeb.PublicApi` in `Release`, configured `ASPNETCORE_ENVIRONMENT=Production` with env-var SQL Server connection strings (`PSITOSL081` — `eShopCatalog_prakathishwaran`, `eShopIdentity_prakathishwaran`) and an ephemeral JWT signing key, and seeded `1,000` catalog items (total `Catalog` rows raised from `12` to `1,012`).
- **D5.2 Workload Modelling & Plugin Probes** (`notes/day05-workload.md`): Documented Little's Law sizing ($N = 20 \times (1 + 4) = 100$ users), the `60/25/15` `20 TPS` traffic mix (`12.0` / `5.0` / `3.0 TPS`), closed vs. open models, and verified `ConcurrencyThreadGroup`, `UltimateThreadGroup`, `ArrivalsThreadGroup`, and `VariableThroughputTimer` (`Throughput Shaping Timer`) in CLI mode against `TodoApi`.
- **D5.3 Main Public API Script** (`scripts/eshop-api-main.jmx`): Property-driven JMX plan using `ConcurrencyThreadGroup`, `OnceOnly` auth (`productmgr@microsoft.com`), `60% List / 25% Get / 15% Create+Update` `ThroughputController`s, `TX_NN_` transactions, status + JSON assertions, and `2–4s` think time.
- **D5.4 Scale Runs & HTML Dashboard Analysis** (`notes/day05-dashboard.md`, `reports/run-log.md`): Executed three 5-minute (`300s`) non-GUI CLI runs (`50`, `100`, `200` users) against freshly restarted Release+Production `PublicApi`, generated HTML dashboards with `-e -o`, and verified regenerating `results/R05-01-regen/index.html` from `.jtl` with `-g`.
- **Week 1 Practice Challenge** (`scripts/week1-challenge.jmx`, `data/challenge_users.csv`, `notes/week1-challenge.md`): Full end-to-end correlated Conduit journey (`setUp` registers + seeds 20 CSV users; main executes `TX_01_Login -> TX_02_CreateArticle (Groovy) -> TX_03_FavoriteRandom -> TX_04_AddComment -> TX_05_GetMyFeed -> TX_06_DeleteArticle`) for `20` users x `300s` with HTML dashboard reporting.

---

## 2. Key numbers

| Deliverable / Run | Script | Workload | Samples | Error % | Avg (ms) | p95 (ms) | p99 (ms) | TPS |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **D5.0** | `scripts/warmup-02.jmx` | `Conduit`, `5u x 1` (`3` comments/user) | 40 | 0.00% | 168.0 | — | — | 15.80 |
| **D5.1 ★** | Seed JMX | `PublicApi` Release+Prod (`1,000` inserts) | 1,001 | 0.00% | 7.0 | — | — | 294.50 |
| **D5.2** | Plugin Probe | `TodoApi` (`4` custom TG/Timer blocks) | 340 | 0.00% | 104.0 | — | — | 20.20 |
| **D5.3 ★ (Smoke)** | `scripts/eshop-api-main.jmx` | `PublicApi`, `5u` (`20s`) | 31 tx | 0.00% | — | — | — | — |
| **R05-01 (`D5.4 ★`)** | `scripts/eshop-api-main.jmx` | `PublicApi`, `50u` (`30s` ramp + `300s`) | 4,490 | 0.00% | 527.3 | 1,019.0 | 1,022.0 | 13.67 |
| **R05-02 (`D5.4 ★`)** | `scripts/eshop-api-main.jmx` | `PublicApi`, `100u` (`30s` ramp + `300s`) | 8,989 | 0.00% | 526.9 | 1,018.0 | 1,021.0 | 27.38 |
| **R05-03 (`D5.4 ★`)** | `scripts/eshop-api-main.jmx` | `PublicApi`, `200u` (`30s` ramp + `300s`) | 17,938 | 0.00% | 527.0 | 1,019.0 | 1,021.0 | 54.63 |
| **W1-challenge** | `scripts/week1-challenge.jmx` | `Conduit`, `20u` (`30s` ramp + `300s`) | 4,474 | 0.00% | 42.8 | 168.0 | 466.3 | 14.73 |

---

## 3. What I observed

- **Global `Content-Type: application/json` breaks FastEndpoints `GET`s (`D5.3`):** Leaving `Content-Type: application/json` inside a global `HeaderManager` caused FastEndpoints (`GET /api/catalog-items` and `GET /api/catalog-items/{id}`) to reject empty-body `GET` calls with `400 Bad Request` in `4–10ms` before handler logic ran. Scoping `Content-Type: application/json` exclusively to `POST`/`PUT` samplers resolved all errors cleanly (`0.00%` error across 31,417 total requests in `R05-01..03`).
- **`ProductManagers` role requirement for Catalog writes (`D5.1`/`D5.3`):** Authenticating as `admin@microsoft.com` (`Administrators`) returns `403 Forbidden` on `POST/PUT /api/catalog-items`; `CreateCatalogItemEndpoint` and `UpdateCatalogItemEndpoint` require `productmgr@microsoft.com` (`ProductManagers`).
- **Bimodal response distribution & built-in `Task.Delay(1000)` (`D5.4`):** `CatalogItemListPagedEndpoint` pauses `1000ms` per request (`p95 = 1,019–1,020ms`, `APDEX = 0.500`), while `GetItem` / `CreateItem` / `UpdateItem` execute in `5–11ms` p95 (`APDEX = 1.000`), pulling overall APDEX to `0.741` and making overall arithmetic average (`527ms`) misleading.
- **No saturation knee by 200 users on `PublicApi`, but clear SQLite write queuing on `Conduit`:** `PublicApi` scaled linearly (`13.67 -> 27.38 -> 54.63 TPS`) with flat `p95 = 1,019ms`. In contrast, 20 users on `Conduit` SQLite produced `4.0ms` p95 on read GETs versus `169–318ms` p95 (`945ms` max) on concurrent writes.
- **SOP 7.2 audit:** Confirmed `View Results Tree` listeners remain `enabled="false"`, every sampler carries assertions, transactions use `TX_NN_` naming, and zero secrets, passwords, connection strings, `.jtl`, or report folders are tracked in Git.

---

## 4. What I learned

- Running `Release` + `ASPNETCORE_ENVIRONMENT=Production` catches real deployment constraints early (for example, `JwtSettingsValidator` rejecting the dev fallback key unless a 32+ byte signing key is injected via env vars).
- Always isolate `POST`/`PUT` `Content-Type` headers away from `GET` samplers in ASP.NET Core / FastEndpoints test plans, and never insert client think time between a random list fetch and a follow-up action that mutates a shared resource.
- Per-transaction `p95`/`p99` plus `APDEX` breakdowns expose artificial delays vs. tail lock contention that a single top-level `Total` average completely hides.

---

## 5. Open questions

- At what user count above `200` (or reduced think time) does `PublicApi` + SQL Server `PSITOSL081` hit its saturation knee, and what happens to `Conduit` write queuing (`466ms` p99 at 20u) under heavier concurrency in Week 2?

---

## 6. Self-check today

- **D5.0 (How did you pick which comment to delete?):** Extracted the comment ID dynamically from `GET /api/articles/{slug}/comments` using JSONPath (`$.comments[*].id`, Match No. `0` for random, falling back to `1` / first) in `scripts/warmup-02.jmx` rather than hard-coding an ID.
- **D5.3 (How do you verify the 60/25/15 mix really ran?):** Divided each business transaction's `# Samples` in `statistics.json` by total business iterations (excluding once-only auth): at `200u`, `9,285` List (`60.1%`), `3,849` Get (`24.9%`), and `~2,302` Create/Update (`14.9%`).
- **D5.4 (`PublicApi` at `100` vs. `200` users):** TPS doubled linearly (`13.67 -> 27.38 -> 54.63 TPS`) while `p95` remained flat (`1,019 -> 1,018 -> 1,019ms`) with `0.00%` errors—no saturation knee reached yet.
- **Challenge (Extractor placement & Little's Law):** Extractors sit directly as children of the producing sampler so variables aren't overwritten by later requests; $20 \times (0.5 + 3) = 70$ users.

---

## 7. Week 1 Competency Self-Ratings (`C01`–`C16`)

*Scale: `1` = Beginner / Need Guidance, `2` = Familiar / Practiced with Help, `3` = Competent Independently, `4` = Strong / Production-Ready, `5` = Mastery (`—` = Scheduled for Week 2).*

| Code | Competency | Week 1 Status / Notes | Rating |
| :--- | :--- | :--- | :---: |
| **C01** | Performance testing concepts (NFR/SLA/SLO, Little's Law) | Practiced Day 1 & Day 5; comfortable calculating $N = \lambda(R+Z)$ and readouts | **4** |
| **C02** | JMeter scripting from scratch & property-driven modular suites | Built speed-scripts (`D4.0`/`D5.0`), Test Fragments + `ModuleController`, `-q` properties | **4** |
| **C03** | Correlation (antiforgery tokens, Conduit JWTs) & Python CSV data | Extracted `__RequestVerificationToken` and JWTs; generated CSV pools via `tools/make_users.py` | **4** |
| **C04** | Assertions, timers (think time/pacing), logic controllers | Applied 6 assertion types, 7 timers, 10 logic controllers, and 60/25/15 / 70/30 mixes | **4** |
| **C05** | Execution at scale (CLI non-GUI; distributed in Week 2) | Executed multi-run non-GUI CLI tests (`50–200u`), `-e -o` and `-g` dashboards *(distributed Day 6)* | **3** |
| **C06** | Client metrics analysis (`p90/p95/p99`, saturation knee, APDEX) | Interpreted bimodal distributions, APDEX weights, and SQLite write tails vs. linear scaling | **4** |
| **C07** | Server-side diagnostics (CPU, memory, thread pool, Query Store) | Scheduled for Days 7–8 (only surface SQLite lock & cold-hash observations so far) | **1** |
| **C08** | VM & infra sizing (vCPU, RAM, disk, network, load gen health) | Scheduled for Days 5–7 | **1** |
| **C09** | Baseline vs. Candidate & regression detection | Scheduled for Day 9 | **—** |
| **C10** | Release-aware risk prediction & executive verdicts | Scheduled for Days 9–10 | **—** |
| **C11** | Web front-end performance (Lighthouse 13, Core Web Vitals) | Scheduled for Days 8–9 | **—** |
| **C12** | Supporting skills (Groovy JSR223, Python tools, Git PRs) | Used Groovy JSON builders/`JsonSlurper` (JDK 27 safe), Python `make_users.py`, Git PR #1 | **3** |
| **C13** | Independent end-to-end release test execution | Built and ran solo `week1-challenge.jmx` end-to-end; scheduled for full release sims Days 9–10 | **3** |
| **C14** | Clear technical reports & stakeholder readout | Authored daily notes, `run-log.md`, `day05-dashboard.md`, and `week1-challenge.md` | **3** |
| **C15** | Scrum team KT coordination & self-KT from diffs | Scheduled for Days 9–10 | **—** |
| **C16** | Off-hours release window discipline | Scheduled for Days 9–10 | **—** |
