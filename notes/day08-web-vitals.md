# Day 8 (D8.1) — Front-End Performance & Core Web Vitals

## 1. Core Web Vitals & Real-User Thresholds (`p75`)

Google evaluates Core Web Vitals at the **75th percentile (`p75`)** of real-user page visits (segmented across mobile and desktop) rather than averages:

| Core Web Vital | Measures | Good (`p75`) | Needs Improvement | Poor (`p75`) |
| :--- | :--- | :---: | :---: | :---: |
| **LCP** (*Largest Contentful Paint*) | **Loading** — render time of the largest visible image or text block in the initial viewport | `<= 2.5 s` | `2.5 s – 4.0 s` | `> 4.0 s` |
| **INP** (*Interaction to Next Paint*) | **Interactivity / Responsiveness** — latency from a user click/tap/keypress to the next visual frame across the session | `<= 200 ms` | `200 ms – 500 ms` | `> 500 ms` |
| **CLS** (*Cumulative Layout Shift*) | **Visual Stability** — sum of unexpected layout shift scores for elements moving without user input | `<= 0.1` | `0.1 – 0.25` | `> 0.25` |

---

## 2. Lighthouse Lab Metrics (`Navigation` Mode)

- **FCP** (*First Contentful Paint*): Time until the browser paints the first text, image, SVG, or non-white canvas element (`good <= 1.8 s`).
- **LCP** (*Largest Contentful Paint*): Time until the primary above-the-fold hero image or heading renders.
- **TTFB** (*Time to First Byte*): Time from navigation start until the first byte of the HTML document arrives from the server — shown inside the **LCP breakdown insight** (TTFB + Resource load delay + Resource load duration + Element render delay).
- **TBT** (*Total Blocking Time*): Total milliseconds between FCP and Time to Interactive spent blocked by **Long Tasks (`> 50 ms`)** on the main JS thread.
- **CLS** (*Cumulative Layout Shift*): Total unexpected visual movement during initial load.
- **Speed Index (`SI`)**: How quickly above-the-fold pixels visually fill in over time (derived from video frames).

---

## 3. Lighthouse Performance Score Weights & Bands

Lighthouse weights five lab metrics into a `0–100` score:

| Metric | Weight |
| :--- | :---: |
| **Total Blocking Time (`TBT`)** | **30%** |
| **Largest Contentful Paint (`LCP`)** | **25%** |
| **Cumulative Layout Shift (`CLS`)** | **25%** |
| **First Contentful Paint (`FCP`)** | **10%** |
| **Speed Index (`SI`)** | **10%** |

- **Score Bands:** **`90–100` = Good (Green)** · **`50–89` = Needs Improvement (Orange)** · **`0–49` = Poor (Red)**.

---

## 4. Lab Data vs Field Data

- **Lab data (Lighthouse):** One simulated cold page load on controlled hardware with fixed CPU/network throttling (e.g., Moto G Power + slow 4G on mobile). Repeatable for CI and release comparisons, **cannot measure real user interactions across a session**, and misses real-device/network diversity.
- **Field data (CrUX / PageSpeed Insights / RUM):** Aggregated measurements from real Chrome users visiting the site over a rolling 28-day window (`p75`). Available **only for public production sites** with sufficient traffic — private/localhost apps like `eShopOnWeb` have no CrUX data.
- **INP vs TBT:** Because a standard single-page-load navigation audit never clicks buttons or types into forms, it cannot measure **INP**. **TBT** measures main-thread blocking during load and acts as the lab proxy for responsiveness (while Lighthouse **Timespan** user flows can directly trigger clicks and record real **INP**).

---

## 5. Lighthouse 13 "Insights" & Back-End Connection

- **Lighthouse 13 (October 2025):** Reorganized many legacy diagnostics/audits into actionable **Insights** (for example, `document-latency-insight` unifies server response time/TTFB, redirect hops, and text compression; `lcp-breakdown-insight` breaks down LCP subparts). **The 5-metric Performance Score formula (`30/25/25/10/10`) did not change.**
- **How back-end performance drives front-end vitals:**
  1. **Slow API/DB/SSR raises TTFB**, which shifts **every downstream load phase right by at least `ΔTTFB`**, raising both **FCP** and **LCP** (and inflating Speed Index).
  2. **Large unoptimized JS bundles or excessive DOM/hydration work** keep the browser's main thread occupied in `> 50 ms` Long Tasks, driving up **TBT** (`30%` of Lighthouse score) and **INP**.
  3. **Missing image dimensions or late dynamic banners** trigger reflows after initial paint, degrading **CLS**.

---

## 6. Self-Check Answer

> **Q:** A page-load audit can't measure INP. What stands in for it, and why?
> **A:** **Total Blocking Time (`TBT`)** stands in for INP during a standard Navigation page-load audit. INP measures how fast the browser paints the next frame after an actual user tap/click/keypress, which a non-interactive page-load audit never performs; TBT sums all excess time (`task duration − 50 ms`) of main-thread **Long Tasks** between FCP and page readiness, directly predicting whether the main thread would be too busy to respond within `<= 200 ms` if a user clicked during load. (To measure true INP in lab tests, use a Lighthouse **Timespan** user flow with Puppeteer clicks.)
