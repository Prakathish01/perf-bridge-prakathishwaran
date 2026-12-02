# Why the Recorded eShopOnWeb Script Fails on Replay (D3.2)

Notes from recording, cleaning, and replaying `scripts/day03-eshop-recorded.jmx` against live `eShopOnWeb` (`https://localhost:5011`). This exercise isolates exact HTTP and ASP.NET Core security failures caused by replaying an uncorrelated browser recording.

## 1. Recording and Cleaning Checklist Applied

When capturing browser traffic with JMeter's HTTP(S) Test Script Recorder (`ApacheJMeterTemporaryRootCA.crt` trusted, browser proxy pointed to recorder, recording controller target):
1. **Static asset noise removed:** Filtered/excluded `.css`, `.js`, `.png`, `.jpg`, `.ico`, `.woff2` requests so the plan reflects only page and form transactions.
2. **Config elements centralized:** Added `HTTP Request Defaults` (`https`, `localhost`, `5011`) and an `HTTP Cookie Manager`.
3. **SOP sampler naming applied:** Renamed every request sequentially with HTTP method and path so failures stand out immediately in `.jtl` and listener tables (`01_GET_/` through `08_POST_/Identity/Account/Logout`).
4. **Tokens left untouched intentionally:** Kept the captured `__RequestVerificationToken` strings exactly as recorded so we could observe the failure mechanism firsthand.

---

## 2. Replay Results (1 User x 1 Loop)

Observed across `8` samples in `results/day03-recorded.jtl` (avg `127.4 ms`, `2` explicit HTTP `400` failures + `2` silent auth redirects):

| Step | Sampler Name | Expected Status | Observed Status | What Actually Happened |
|---|---|---|---|---|
| 1 | `01_GET_/` | `200 OK` | `200 OK` | Loaded catalog home page and set a new antiforgery cookie |
| 2 | `02_GET_/Identity/Account/Login` | `200 OK` | `200 OK` | Returned login form with a **fresh** `__RequestVerificationToken` (ignored by script) |
| 3 | `03_POST_/Identity/Account/Login` | `302 -> 200 /` | **`400 Bad Request`** | Rejected stale recorded token (`Input.__RequestVerificationToken` mismatch) |
| 4 | `04_GET_/?BrandFilterApplied=2` | `200 OK` | `200 OK` | Public catalog filter worked even though user was not signed in |
| 5 | `05_POST_/Basket` | `302 -> 200 /Basket` | **`400 Bad Request`** | Rejected stale recorded antiforgery token on Add-to-Basket form |
| 6 | `06_GET_/Basket/Checkout` | `200 OK` (Checkout) | **`302 Found -> /Identity/Account/Login`** | User was unauthenticated (`EshopIdentifier` cookie missing), bounced to Login (`200`) |
| 7 | `07_POST_/Basket/Checkout` | `302 -> /Basket/Success` | **`302 Found -> /Identity/Account/Login`** | Unauthenticated POST bounced to Login (`200`) instead of placing an order |
| 8 | `08_POST_/Identity/Account/Logout` | `302 -> 200 /` | **`302 Found -> /Identity/Account/Login`** | Logout requires `[Authorize]` + valid token; unauthenticated request bounced |

---

## 3. Root Causes of Failure

### Cause 1: Antiforgery Double-Submit Token Mismatch (`400 Bad Request`)
ASP.NET Core Razor Pages enforce `[ValidateAntiForgeryToken]` automatically on state-changing `POST` handlers (`/Identity/Account/Login`, `/Basket`, `/Basket/Checkout`, `/Identity/Account/Logout`). During `02_GET_/Identity/Account/Login` and `01_GET_/`, the server issues two linked secrets:
- An encrypted `.AspNetCore.Antiforgery.*` cookie stored by `HTTP Cookie Manager`.
- A matching hidden `<input name="__RequestVerificationToken" type="hidden" value="..." />` embedded inside the HTML `<form>`.

On POST, ASP.NET Core decrypts both and checks that they belong to the same user/session and token pair. Even though `HTTP Cookie Manager` stored the replay session's **new** antiforgery cookie, the script posted the **old** hard-coded token from recording time. Because cookie and form field did not match, Kestrel returned `400 Bad Request` immediately without even entering the Login or Basket handlers.

### Cause 2: Unasserted Auth Redirect Masking (`302 Found -> 200 OK`)
When `03_POST_/Identity/Account/Login` failed with `400`, the server never issued the `EshopIdentifier` authentication cookie. Later steps (`06_GET_/Basket/Checkout`, `07_POST_/Basket/Checkout`) hit `[Authorize]`, received `302 Found` redirecting to `/Identity/Account/Login?ReturnUrl=%2FBasket%2FCheckout`, and got `200 OK` rendering the Login page. With JMeter's default "follow redirects + treat 200 as success" behavior, those failed business steps looked green in summary stats even though zero orders were placed (`Orders` table unchanged).

---

## 4. What Correlation Fixes (Bridge to D3.4)

To make replay succeed reliably across multiple users and iterations:
1. Keep `HTTP Cookie Manager` (`clearEachIteration=true`) so each virtual user manages isolated `.AspNetCore.Antiforgery.*` and `EshopIdentifier` cookies.
2. Extract `__RequestVerificationToken` with a `BoundaryExtractor` (default `NOT_FOUND`) before every form POST:
   - Extract from `02_GET_/Identity/Account/Login` -> pass into `03_POST_/Identity/Account/Login`.
   - Extract from `04_GET_/?BrandFilterApplied=2` -> pass into `05_POST_/Basket`.
   - Extract from `06_GET_/Basket/Checkout` -> pass into `07_POST_/Basket/Checkout`.
   - Extract from `07_POST_/Basket/Checkout` (`/Basket/Success` page header logout form) -> pass into `08_POST_/Identity/Account/Logout`.
3. Add explicit `Response Assertion` checks verifying `token != NOT_FOUND`, `Log Out` after login, `Thanks for your Order!` after checkout, and no `Forgot your password` redirect on protected pages.

---

## 5. Self-Check

**Why did the recorded script fail on replay?**

The recorded script sent stale, hard-coded `__RequestVerificationToken` form values captured during the original browser session. When replayed, ASP.NET Core generated fresh antiforgery cookies, saw the old tokens did not match the new cookies, rejected Login and Add-to-Basket with `400 Bad Request`, and silently redirected unauthenticated Checkout requests (`302 -> 200`) back to the Login page.
