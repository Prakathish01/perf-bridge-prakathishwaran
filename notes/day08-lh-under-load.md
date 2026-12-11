# Day 8 (D8.4) — Lighthouse Under Soak Load (`280` Users)

## 1. Execution Window

During minutes `27.0–27.5` (`12:15:34 – 12:16:05`) of the 60-minute `PublicApi` soak test (`R08-01_soak_280u`), launched `eShopOnWeb.Web` (`https://localhost:5001/`) against the same local SQL Server instance and ran **3 Desktop Lighthouse audits** (`home-load-desktop-1..3`).

*(Logged in `reports/run-log.md`: during this 31-second window, Chrome's CPU/DB activity overlapped `R08-01`, coinciding with a transient mid-soak `p95` bump to `1,055 ms` around `t = 1,675s` in `reports/day08-soak-timeline.png`.)*

---

## 2. Idle vs Under-Load Comparison (`Desktop` Home Page)

| Metric | Idle Median (`D8.2`, `n=5`) | Under-Load Runs (`1, 2, 3`) | Under-Load Median (`n=3`) | Delta (`Load − Idle`) |
| :--- | :---: | :---: | :---: | :---: |
| **Performance Score** | `96` (`90–96`) | `97, 86, 98` | **`97`** | `+1` |
| **TTFB (ms)** | `45` | `67, 66, 30` | **`66`** | **`+21 ms` (`+46.7%`)** |
| **FCP (ms)** | `416.2` | `420.2, 620.0, 404.1` | **`420.2`** | **`+4.0 ms` (`+1.0%`)** |
| **LCP (ms)** | `1,456.2` | `1,200.2, 1,711.5, 1,184.1` | **`1,200.2`** | **`−256.0 ms`** *(see note)* |
| **Speed Index (ms)** | `420.3` | `420.2, 620.0, 573.3` | **`573.3`** | **`+153.1 ms` (`+36.4%`)** |
| **CLS** | `0.031` | `0.000, 0.171, 0.000` | **`0.000`** | `−0.031` |

---

## 3. Analysis & Lab Limitation

1. **TTFB & Speed Index moved upward under load:** Median **TTFB increased `+21 ms` (`45 → 66 ms`)** (peaks `66–67 ms` vs idle `36–54 ms`) and **Speed Index worsened by `+153.1 ms` (`420.3 → 573.3 ms`)** while Run 2 (`LCP = 1,711.5 ms`, `FCP = 620.0 ms`, `CLS = 0.171`) caught an active `280u` burst/GC cycle.
2. **Why median LCP (`1,200.2 ms`) did not rise monotonically:** With `n = 3` and a small `+21 ms` back-end TTFB shift (`PublicApi` CPU was only `~1.5%`, SQL Server not yet saturated), single-machine desktop image decode/render variance (`~250–500 ms` spread across `1,184–1,712 ms`) exceeds the `+21 ms` server delta.
3. **Lab contention caveat:** Because **eShopOnWeb.Web, PublicApi, SQL Server, JMeter (`280` threads), and headless Chrome** all share one laptop, both server CPU contention and Chrome browser-process CPU throttling contribute to the variance (including Speed Index `+153 ms` and the mid-soak `1,055 ms` API blip). On a real project, **Lighthouse runs on an isolated client host** so back-end TTFB shifts are measured cleanly without browser/generator CPU contention.

---

## 4. Self-Check Answer

> **Q:** Back-end load raised TTFB by X ms. How much of the LCP change does that explain?
> **A:** Back-end load raised median **TTFB by `+21 ms` (`45 → 66 ms`)**. At `1:1` propagation (`ΔTTFB = +21 ms`), that accounts for `+21 ms` of baseline shift — which is **under `10%`** of the observed `±250 ms` run-to-run LCP scatter (`1,184 – 1,711.5 ms`, median `1,200.2 ms`), showing that `280u` back-end load added only minor server wait (`+21 ms`) while Speed Index (`+153 ms`) and Run 2's spike (`1,711.5 ms`) were mainly local browser/OS CPU contention rather than back-end saturation.
