# Core JMeter Lab Notes (TodoApi & eShopOnWeb)

Observations from building and executing `scripts/day02-core-lab.jmx` against `TodoApi` (`Release` build on `http://127.0.0.1:5050`) and running Cookie Manager and Embedded Resources experiments on `eShopOnWeb` (`https://localhost:5011`).

---

## 1. TodoApi Lab (`scripts/day02-core-lab.jmx`)

### Plan Structure & Elements Verified
- **User Defined Variables & HTTP Request Defaults:** Externalised `protocol` (`${__P(protocol,http)}`), `host` (`${__P(host,127.0.0.1)}`), and `port` (`${__P(port,5050)}`), allowing CLI overrides via `-J` without modifying samplers.
- **HTTP Header Manager:** Set `Content-Type: application/json` and `Accept: application/json` once at Test Plan level so all JSON `POST`/`PUT` requests inherit them automatically.
- **`setUp Thread Group`:** Ran 1 thread × 20 loops *before* the main Thread Group, seeding 20 items (`201 Created`, 0% errors, average `10.8 ms`).
- **Main `Thread Group` (tested 5 threads × 2 loops, 2s ramp-up):**
  - `01_GET_/todoitems?complete=false`: `200 OK` (10/10 passed, avg `4.9 ms`).
  - `02_POST_/todoitems`: `201 Created` (10/10 passed, avg `2.9 ms`), extracting dynamic `createdTodoId` (`$.id`) for `PUT`/`DELETE`.
  - `03_PUT_/todoitems/{id}` & `04_DELETE_/todoitems/{id}`: `204 No Content` (10/10 passed).
  - `05_POST_/lab/echo`: `200 OK` (10/10 passed, avg `1.2 ms`).
  - `06_GET_/lab/delay/5000 (2s Timeout)`: Configured `Response Timeout = 2000 ms`; all 10 samples cleanly timed out at **`2001.1 ms` avg** with `java.net.SocketTimeoutException: Read timed out` instead of hanging for 5 seconds.
  - `07_GET_/lab/payload/500`: `200 OK` (10/10 passed, avg `15 ms`, returning 500 KB).
- **`tearDown Thread Group`:** Ran 1 thread × 20 loops *after* the main Thread Group finished, deleting the 20 seeded items (`204 No Content`, 20/20 passed, avg `1.4 ms`).
- **Thread Group Options Observed:** Tested Number of Threads (`${__P(users,5)}`), Ramp-up (`${__P(rampup,2)}`), Loop Count (`${__P(loops,2)}`), Scheduler duration (`${__P(duration,60)}`), and `"Action to be taken after a Sampler error"` (`continue` vs `startnextloop` vs `stopthread`).

---

## 2. eShopOnWeb Experiments (`https://localhost:5011`)

### A. Login With vs Without `HTTP Cookie Manager`
| Configuration | `GET /Identity/Account/Login` | `POST /Identity/Account/Login` | `GET /Basket/Checkout` | Outcome |
| :--- | :--- | :--- | :--- | :--- |
| **Without Cookie Manager** | `200 OK` (`440 ms`) | **`400 Bad Request`** (`60 ms`) | **`302 Found`** (redirect to Login) | **Failed.** Without the Cookie Manager, JMeter discards the `.AspNetCore.Antiforgery.*` cookie and fails to retain the `EshopIdentifier` login cookie. |
| **With Cookie Manager** | `200 OK` (`34 ms`) | **`302 Found`** (`146 ms`, Location `/`) | **`200 OK`** (`211 ms`, `4,774 bytes`) | **Passed.** Cookie Manager automatically stored and replayed both the antiforgery cookie and auth cookie. |

### B. Retrieve All Embedded Resources (Home Page `/`)
| Mode | Requests Sent | Elapsed Time | Bytes Downloaded | Observation |
| :--- | :--- | :--- | :--- | :--- |
| **Disabled (HTML only)** | 1 | `38 ms` | `20,030` | Fastest and lightest; only fetches the HTML document. |
| **Enabled (Sequential)** | 30 (1 HTML + 29 CSS/JS/img) | `908 ms` | `1,957,170` (~1.96 MB) | Downloads every static asset one after another—slowest response time. |
| **Enabled (Parallel Pool = 6)** | 30 (1 HTML + 29 CSS/JS/img) | `229 ms` | `1,957,170` (~1.96 MB) | ~4× faster than sequential (`229 ms` vs `908 ms`), closely matching how real browsers open up to 6 parallel connections per host. |

---

## Self-Check
**How many requests do 10 threads × 5 loops send, and what does a 10-second ramp-up do?**
Each thread executes all samplers in the Thread Group 5 times, so 10 threads × 5 loops equals **50 full iterations** (50 × the number of samplers in the Thread Group). A **10-second ramp-up** tells JMeter to spread starting the 10 threads evenly over 10 seconds (roughly 1 new virtual user every 1 second) rather than launching all 10 simultaneously at $t = 0$.
