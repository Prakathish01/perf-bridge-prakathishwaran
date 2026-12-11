# Day 8 (D8.2) — Lighthouse Audits: Desktop & Mobile Medians (`30` Runs)

## 1. Test Setup & Methodology

Audited three `eShopOnWeb.Web` pages (`Release` build, `ASPNETCORE_ENVIRONMENT=Docker`, local SQL Server) on both **Desktop** (`--preset=desktop`) and **Mobile** (default emulated Moto G Power + Slow 4G throttling) using **Lighthouse `13.8.0`** (`--only-categories=performance`) in headless Chrome (`5` runs each = **`30` runs total**), summarized with `tools/lh_median.py`:

- **Home:** `https://localhost:5001/`
- **Filtered Catalog (Day 2 URL):** `https://localhost:5001/?BrandFilterApplied=2`
- **Login:** `https://localhost:5001/Identity/Account/Login`

```powershell
1..5 | ForEach-Object {
  lighthouse https://localhost:5001/ --only-categories=performance --preset=desktop `
    --output=json --output=html --output-path="lighthouse/runs/home-desktop-$_" `
    --chrome-flags="--headless=new"
}
python tools/lh_median.py lighthouse/runs
```

---

## 2. Median Results Across `30` Runs (`n = 5` Per Page & Device)

| Page | Device | Score Range | Median Score | TTFB (ms) | FCP (ms) | LCP (ms) | TBT (ms) | CLS | Speed Index (ms) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Home** (`/`) | Desktop | `90–96` | **96** | 45 | 416.2 | 1,456.2 | 0 | 0.031 | 420.3 |
| **Home** (`/`) | Mobile | `55–76` | **55** | 18 | 1,804.6 | 6,677.7 | 0 | **0.523** | 1,804.6 |
| **Catalog Filtered** (`/?BrandFilterApplied=2`) | Desktop | `97–98` | **98** | 4 | 363.1 | 1,096.7 | 0 | 0.000 | 363.1 |
| **Catalog Filtered** (`/?BrandFilterApplied=2`) | Mobile | `71–77` | **77** | 3 | 1,653.9 | 6,079.6 | 0 | 0.000 | 1,653.9 |
| **Login** (`/Identity/Account/Login`) | Desktop | `99–100` | **99** | 5 | 614.5 | 760.5 | 0 | 0.005 | 614.5 |
| **Login** (`/Identity/Account/Login`) | Mobile | `86–99` | **99** | 3 | 1,653.8 | 1,668.2 | 0 | 0.006 | 1,663.5 |

### Observations
- **Desktop vs Mobile gap:** Every page passes cleanly on Desktop (`Score 96–99`, `LCP <= 1.46 s`), whereas Mobile drops to **Needs Improvement (`55` on Home, `77` on Catalog)** solely due to **LCP `6.08–6.68 s`** under simulated mobile bandwidth throttling and **CLS `0.523`** on Home mobile.
- **Zero main-thread JS blocking:** `TBT = 0 ms` on every page and device — server-rendered Razor pages ship little blocking client JS, so score penalties come entirely from **image payloads / missing cache headers (`LCP`)** and **layout shifts (`CLS`)**.

---

## 3. Top Three Lighthouse 13 Insights Per Page (Estimated Savings)

### Home (`/`)
1. **`cache-insight` (Use efficient cache lifetimes):** Est. savings **`2,592 KiB`** transfer (`~700 ms` desktop / **`4,300 ms` mobile** LCP savings) — static catalog images/assets lack long-lived `Cache-Control` headers.
2. **`image-delivery-insight` (Improve image delivery):** Est. savings **`1,814 KiB` desktop / `1,802 KiB` mobile** (`~500 ms` desktop / **`3,000 ms` mobile** LCP savings) — unoptimized PNG/JPEG hero and catalog product images can be compressed / served as WebP/AVIF.
3. **`render-blocking-insight` & `unused-css-rules`:** Blocking `<link>` stylesheets cost **`120 ms` desktop / `830 ms` mobile**, with `138–139 KiB` unused Bootstrap CSS rules (`~100 ms` desktop / `750 ms` mobile savings).

### Filtered Catalog (`/?BrandFilterApplied=2`)
1. **`cache-insight` (Use efficient cache lifetimes):** Est. savings **`1,235 KiB`** (`~700 ms` desktop / **`4,350 ms` mobile**).
2. **`image-delivery-insight` (Improve image delivery):** Est. savings **`593 KiB`** (`~500 ms` desktop / **`3,000 ms` mobile**).
3. **`render-blocking-insight` & `unused-javascript`:** Render-blocking CSS adds **`150 ms` desktop / `890 ms` mobile**, alongside `241 KiB` unused JS (`~1,050 ms` mobile savings) and `138 KiB` unused CSS.

### Login (`/Identity/Account/Login`)
1. **`cache-insight` (Use efficient cache lifetimes):** Est. savings **`604 KiB`** (`~150 ms` desktop / **`850 ms` mobile**).
2. **`render-blocking-insight` (Render-blocking requests):** Synchronous Bootstrap/site CSS delays paint by **`150 ms` desktop / `850 ms` mobile**.
3. **`unused-css-rules` & `unused-javascript`:** `135–136 KiB` unused CSS (`~100 ms` desktop / `750 ms` mobile) and `285 KiB` unused jQuery/validation JS (`191 KiB` unminified JS).

---

## 4. Self-Check Answer

> **Q:** Your score ranged from 78 to 91 across runs. Which number do you report, and why?
> **A:** **Report the median (50th percentile)** across 5+ identical runs (just as `home-mobile` ranged `55–76` here and we reported `55`, or `login-mobile` ranged `86–99` and we reported `99`). Lighthouse simulates one live browser load on shared CPU/timers where JIT warmup, OS background scheduling, or cache state can skew a single outlier up or down; the **median rejects one-off noise**, whereas an **average gets pulled by skewed outliers** and picking the **best run cherry-picks non-reproducible luck**.
