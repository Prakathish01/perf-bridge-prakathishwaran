# Week 1 Practice Challenge - Conduit API Summary

## 5-Line Run Summary

1. **Test Configuration & Outcome:** Ran `scripts/week1-challenge.jmx` against Release `Conduit` (`ASPNETCORE_ENVIRONMENT=Production`, ephemeral SQLite DB) in CLI mode (`20` users, `30s` ramp-up, `300s` duration, `20` CSV users registered + seeded in `setUp`) generating `4,474` HTTP samples (`~623–640` full user journeys), `0.00%` errors, `14.73 TPS` overall throughput, and `0.998` APDEX.
2. **Per-Transaction p95 & TPS:** `TX_01_Login` `125.9 ms` (`2.13 TPS`), `TX_02_CreateArticle` `318.0 ms` (`2.13 TPS`), `TX_03_FavoriteRandom` `316.0 ms` (`2.14 TPS`), `TX_04_AddComment` `169.0 ms` (`2.15 TPS`), `TX_05_GetMyFeed` `4.0 ms` (`2.13 TPS`), `TX_06_DeleteArticle` `316.8 ms` (`2.14 TPS`).
3. **Key Observation:** Read endpoints (`03a_GET /api/articles` at `4.0 ms` p95, `TX_05_GetMyFeed` at `4.0 ms` p95) stayed consistently fast under 20 users, whereas concurrent SQLite write operations (`Create`, `Favorite`, `Comment`, `Delete`) exhibited heavy tail queuing (`169–318 ms` p95, `475–490 ms` p99, `935–945 ms` max).
4. **Correlated Flow & Race-Condition Fix:** Initial 5-user smoke testing caught two `404` errors on `03b_POST /api/articles/{favSlug}/favorite` caused by a `1–3s` think gap after `03a_GET` during which another thread deleted its temporary article; seeding `20` persistent `challenge-seed` baseline articles in `setUp` and keeping `03a_GET -> 03b_POST` atomic eliminated the race (`0.00%` errors across both smoke and 5-minute load runs).
5. **Open Question:** How high does SQLite write lock queuing (`p99` `466 ms` at 20 users) escalate if concurrency is pushed to `50–100` users or switched to PostgreSQL / SQL Server in Week 2?

---

## Challenge Deliverables & Metrics

- **JMX Plan:** `scripts/week1-challenge.jmx` (`View Results Tree` disabled, `TX_NN_` transaction controllers, `NN_METHOD_<path>` samplers, assertions on every sampler, property-driven `${__P(...)}`)
- **CSV User Pool:** `data/challenge_users.csv` (`20` synthetic users generated with `python tools/make_users.py --count 20`)
- **HTML Dashboard:** `results/W1-challenge-report/index.html` (`-n -t -l results/W1-challenge.jtl -e -o results/W1-challenge-report`)

| Transaction | Samples | Err % | Avg (ms) | Min / Max (ms) | p90 / p95 / p99 (ms) | TPS |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `TX_01_Login` | 640 | 0.00% | 94.3 | 80 / 422 | 113.0 / 125.9 / 246.6 | 2.13 |
| `TX_02_CreateArticle` | 639 | 0.00% | 50.1 | 0 / 939 | 166.0 / 318.0 / 490.0 | 2.13 |
| `TX_03_FavoriteRandom` | 638 | 0.00% | 49.8 | 0 / 940 | 169.0 / 316.0 / 475.4 | 2.14 |
| `TX_04_AddComment` | 634 | 0.00% | 42.3 | 0 / 945 | 163.0 / 169.0 / 475.6 | 2.15 |
| `TX_05_GetMyFeed` | 625 | 0.00% | 2.3 | 0 / 22 | 3.0 / 4.0 / 5.7 | 2.13 |
| `TX_06_DeleteArticle` | 623 | 0.00% | 57.1 | 0 / 935 | 167.6 / 316.8 / 481.0 | 2.14 |
| **Total (HTTP)** | **4,474** | **0.00%** | **42.8** | **0 / 945** | **158.0 / 168.0 / 466.3** | **14.73** |

---

## Closed-Notes Self-Check

- **(a) Where does each extractor sit and why?**  
  Each `JSONPostProcessor` (`seedToken` under `00_POST_/api/users`, `authToken` under `01_POST_/api/users/login`, `mySlug` under `02_POST_/api/articles`, `favSlug` under `03a_GET_/api/articles?limit=20`, and `commentId` under `04_POST_/api/articles/{mySlug}/comments`) sits as a **direct child** of the exact `HTTPSamplerProxy` whose response produces that value. Putting an extractor at Thread Group scope would re-execute it after every unrelated sampler and overwrite captured variables with default error values (`TOKEN_NOT_FOUND` / `SLUG_NOT_FOUND`).

- **(b) Little's Law sizing (`20 TPS`, `0.5 s` response time, `3 s` think time):**  
  $$N = \lambda \times (R + Z) = 20 \times (0.5 + 3) = \mathbf{70\text{ concurrent virtual users}}$$
