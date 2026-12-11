# Day 8 (D8.6) — Lighthouse User Flow: Logged-In Journey

## 1. Script & Security Setup

Implemented `lighthouse/flow-login-basket.mjs` (`type: "module"` in `lighthouse/package.json` using `lighthouse` `13.8.0` and `puppeteer` `26.1.0`), reading credentials strictly from environment variables (`ESHOP_URL`, `ESHOP_USER`, `ESHOP_PASSWORD`) with zero hard-coded passwords.

Three flow stages captured in a single report (`lighthouse/runs/flow-login-basket.html`, screenshot saved as `reports/day08-flow-report.png`):
1. **Navigation (`Home (cold load)`):** Cold navigation to `/` under Lighthouse's default emulated Moto G Power / Slow 4G profile (`TBT = 0 ms`, `LCP = 6.7 s`).
2. **Timespan (`Log in and add an item`):** Clicks `a[href*="/Account/Login"]`, types `#Input_Email` and `#Input_Password`, submits `button[type="submit"].btn-default`, waits for catalog reload, and clicks the first `input.esh-catalog-button` (`[ ADD TO BASKET ]`).
3. **Snapshot (`Basket page`):** Evaluates DOM, accessibility, and visual state of `/Basket` with the added item present.

---

## 2. Captured Flow Metrics (`lighthouse/runs/flow-login-basket.json`)

| Step | Mode | Performance Score | Key Metrics Recorded |
| :--- | :--- | :---: | :--- |
| **1. Home (cold load)** | `navigation` | `74` | `LCP = 6.7 s`, `TBT = 0 ms`, `CLS = 0.094` |
| **2. Log in and add an item** | `timespan` | `96` | **`INP = 90 ms`**, **`TBT = 160 ms`**, `CLS = 0` |
| **3. Basket page** | `snapshot` | *(snapshot mode — no load score)* | Full authenticated DOM & layout snapshot |

- **Timespan responsiveness (`INP = 90 ms`, `TBT = 160 ms`):** Real interaction latency from clicking Login / Submit / Add-to-Basket stayed well within Google's **`<= 200 ms` Good INP band**, showing only minor `160 ms` total blocking work during page transitions and zero layout shift (`CLS = 0`).

---

## 3. Self-Check Answer

> **Q:** Why can't a normal Lighthouse run audit the basket page, and what does the timespan step measure?
> **A:**
> 1. **Why normal Navigation audits miss `/Basket`:** A standard Lighthouse CLI navigation audit opens a fresh, unauthenticated incognito browser session with empty cookies; navigating directly to an authenticated or state-dependent flow either redirects to `/Identity/Account/Login` (`302`) or renders an empty basket, never exercising the logged-in state.
> 2. **What the Timespan step measures:** Unlike a cold Navigation audit (which cannot click or type), `flow.startTimespan()` → `flow.endTimespan()` records metrics **while Puppeteer actively interacts with the page** — capturing real **`INP` (`90 ms` here)**, **`TBT` (`160 ms` here)**, and runtime **`CLS` (`0`)** across navigation, form entry, and button clicks.
