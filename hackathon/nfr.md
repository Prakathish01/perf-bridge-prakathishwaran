# Non-Functional Requirements (NFR) - Year-End Gift Rush

Scenario: Year-End Gift Rush on eShopOnWeb (6:00 PM evening rush through New Year)
Targets: Web Store (`https://localhost:5001`) and Public API (`https://localhost:5099`)
Assigned Gift Filter (Learner 5): Gift Type = Mug (`CatalogTypeId = 1`), Brand = All (no `CatalogBrandId` filter)

Note from DB check (`eShopCatalog_prakathishwaran`): `TypeId = 1` (Mug) / `BrandId = 1` (Azure) has 63,159 items, while T-Shirt (2) and Sheet (3) currently have 0 items.

---

## 1. Customer Interview Notes

| # | Question | Customer Response | Test Requirement |
|---|---|---|---|
| Q1 | How many shoppers are online during the busiest evening hour, and how many should we simulate concurrently? | Simulate 10 concurrent evening buyers (matching the 10 test accounts), looping continuously through the rush. | 10 virtual users (1 CSV user per thread, Thread Group loop = 1, Infinite Loop Controller inside) |
| Q2 | How fast do they arrive at 6:00 PM, and how long should the test run? | All 10 shoppers arrive within 10 seconds and keep browsing and buying for an 8-minute window. | 10s ramp-up, 470s hold (480s total duration), 2-5s think time between steps |
| Q3 | What counts as fast enough for search (T02 API / T03 UI) and cart/payment (T05 / T06)? | Every step should finish within 2 seconds at p90. Search felt slow last year and payment hung. | p90 <= 2000 ms for T01-T08 |
| Q4 | What error rate is acceptable during the rush? | 0% errors on cart total calculation (T05) and checkout/payment (T06). Under 1% on login, browsing, and logout. | 0.0% max error on T05 and T06; < 1.0% on T01-T04, T07, T08 |
| Q5 | What must never break with orders and payment totals? | No double charges, no lost orders, no leftover items in the cart after checkout, and order totals must always equal price x quantity. | Every successful checkout creates 1 order, 0 leftover basket items, and total = price x quantity |
| Q6 | What server CPU and memory limits apply? | No hard customer numbers given; use standard server health limits. | CPU < 80% sustained, Available Memory >= 1,024 MB |

---

## 2. Transaction Targets (T01-T08)

| ID | Transaction | p90 Target | Max Error Rate | Source |
|---|---|---:|---:|---|
| T01 | Login (UI) | <= 2000 ms | < 1.0% | Q3, Q4 |
| T02 | Search (API - authenticate + catalog-items) | <= 2000 ms | < 1.0% | Q3, Q4 |
| T03 | Search (UI - Mug / All) | <= 2000 ms | < 1.0% | Q3, Q4 |
| T04 | Add to cart (`POST /Basket`) | <= 2000 ms | < 1.0% | Q3, Q4 |
| T05 | Pay (`POST /Basket/Update` qty 1-3 & total check) | <= 2000 ms | 0.0% | Q3, Q4, Q5 |
| T06 | Checkout (`GET`/`POST /Basket/Checkout`) | <= 2000 ms | 0.0% | Q3, Q4, Q5 |
| T07 | My Orders (`GET /order/my-orders` & total verify) | <= 2000 ms | < 1.0% | Q3, Q4 |
| T08 | Logout (`POST /Identity/Account/Logout`) | <= 2000 ms | < 1.0% | Q3, Q4 |

---

## 3. Load Profile & Server Health Limits

- Virtual Users: 10 (each thread locks onto one row from `users.csv`)
- Ramp-up: 10 seconds
- Hold Time: 470 seconds (480 seconds / 8 minutes total)
- Think Time: Uniform Random Timer, 2000-5000 ms between steps
- PerfMon CPU (`Processor(_Total)\% Processor Time`): < 80% sustained average during steady load (note: JMeter runs on the same laptop as the app, so client overhead is included)
- PerfMon Memory (`Memory\Available MBytes`): >= 1,024 MB free throughout the run, with no steady downward leak trend

---

## 4. Data Integrity Rules (Go / No-Go)

If either of these fails, the release is a No-go regardless of response times:

1. Order integrity: Every successful `T06_Checkout` in JMeter must produce 1 row in `dbo.Orders` with its matching `dbo.OrderItems` rows. Zero lost orders, zero duplicates, and zero leftover rows in `dbo.BasketItems` after completed checkouts (checked user by user).
2. Total accuracy: For every order, `SUM(oi.UnitPrice * oi.Units)` in SQL must match `price * quantity` (`dbo.Catalog.Price` x the user's `quantity` in `users.csv`), matching the UI totals checked in T05 and T07.
