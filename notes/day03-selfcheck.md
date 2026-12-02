# Day 3 Self-Check (D3.1 - D3.7)

Closed-notes answers covering every Day 3 concept, live failure mode observed during testing, and the 1-minute correlation explanation.

---

## 1. Why did the recorded `eShopOnWeb` script fail? (D3.2 / D3.7)

The recorded script failed because it replayed hard-coded `__RequestVerificationToken` values captured during the original recording while ASP.NET Core generated a brand-new `.AspNetCore.Antiforgery.*` cookie on replay. Because the old form token did not match the new cookie, `POST /Identity/Account/Login` and `POST /Basket` returned `400 Bad Request`, no `EshopIdentifier` auth cookie was issued, and downstream Checkout requests silently redirected (`302 Found -> 200 OK`) back to the Login page.

---

## 2. What did you correlate and what fixed it? (D3.4 / D3.7)

1. **Cookies (`HTTP Cookie Manager`):** Enabled `clearEachIteration = true` so each thread maintains clean `.AspNetCore.Antiforgery.*` and `EshopIdentifier` cookies without leaking sessions between iterations.
2. **Dynamic CSRF tokens (`BoundaryExtractor` -> `${token}`):** Extracted the hidden `<input name="__RequestVerificationToken" type="hidden" value="...">` from every preceding GET/render step (`02_GET` before Login, `04_GET` before Add to Basket, `06_GET` before Checkout, and `07_POST` `/Basket/Success` before Logout), defaulting to `NOT_FOUND`.
3. **Fail-fast assertions (`ResponseAssertion`):** Added assertions verifying `${token}` is not `NOT_FOUND`, login response contains `Log Out`, checkout renders `Thanks for your Order!`, and protected pages do not bounce to `Forgot your password`.
4. **Concurrent test-data fixes uncovered under load:**
   - Having all 10 parallel threads check out as one shared `demouser@microsoft.com` account caused EF `500` concurrency collisions inside `DeleteBasketAsync`. Registering a unique account per thread in a `OnceOnlyController` eliminated shared basket lock contention.
   - Moving `UserParameters` (`per_iteration = true`) inside the `00a_GET_/Identity/Account/Register` sampler prevented JMeter from regenerating `userEmail` and `userPass` before `03_POST_/Identity/Account/Login`, ensuring all `30` checkouts completed cleanly (`Orders: 16 -> 46`, `0%` errors).

---

## 3. What breaks when any value is hard-coded in Conduit CRUD? (D3.5 / D3.7)

- **Hard-coded JWT `token`:** Fails with `401 Unauthorized` as soon as the token expires, when a different signing key is active, or when attempting to `PUT`/`DELETE` an article owned by another user (`403 Forbidden`).
- **Hard-coded `username`, `email`, or article `title`:** Concurrent threads or repeated test runs collide on database unique constraints (`422 Unprocessable Entity` on duplicate user registration, or slug conflicts on article creation).
- **Hard-coded article `slug`:** `GET /api/articles/{slug}`, `PUT`, and `DELETE` fail with `404 Not Found` on repeat runs or after `DELETE` removes the original record. Furthermore, because Conduit regenerates `$.article.slug` whenever `PUT` updates an article's `title`, failing to re-extract `slug` after `PUT` causes the subsequent `DELETE` step to fail with `404 Not Found`.

---

## 4. Variable or property for the user count - which, and why? (D3.1)

Use a **property** (`${__P(users,1)}`). A JMeter property is global across the entire test plan and can be overridden cleanly from the command line using `-Jusers=5` (for example in CI or shell scripts) without touching the `.jmx` file. JMeter variables (`${var}`) are private to each thread after startup and cannot be set via `-J`. Also note that `User Defined Variables` (`Arguments`) only evaluates functions once at startup, whereas `User Parameters` (`per_iteration=true`) generates fresh values per thread/iteration.

---

## 5. Which extractor for a JSON field vs. a hidden HTML input, and why? (D3.3)

- **JSON field (like `$.user.token` or `$.article.slug`):** Use **JSON Extractor** (`JSONPostProcessor`). It parses JSON structurally with JSONPath (`$.article.slug`) regardless of key ordering, whitespace, or nested objects, whereas regex breaks if formatting changes.
- **Hidden HTML `<input>` (like `__RequestVerificationToken`):** Use **Boundary Extractor** (fastest and cleanest when clear left/right strings wrap the token, e.g., `name="__RequestVerificationToken" type="hidden" value="` and `"`) or **CSS Selector Extractor** (`input[name="__RequestVerificationToken"]`, attribute `value`) when you want DOM-level matching without writing brittle regex patterns. Regex works as a fallback when no clean boundary or CSS attribute exists. Always set `Default Value = NOT_FOUND` so a broken selector is immediately obvious.

---

## 6. What do `Recycle on EOF` and `Sharing mode` do in CSV Data Set Config, and what breaks login users if wrong? (D3.6)

- **Recycle on EOF (`True` / `False`):** Controls whether JMeter wraps back to row 1 after reaching the last line of `users.csv`. If left `True` during a `setUp Thread Group` that registers users (`POST /api/users`), wrapping around re-submits already registered users and fails with `422` errors unless you cap loops carefully; setting `Recycle on EOF = False` with `Stop thread on EOF = True` reads each CSV row cleanly once.
- **Sharing mode (`All threads`, `Current thread group`, `Current thread`):** Controls which threads share the same file reader pointer. Using `Current thread` gives every virtual user its own pointer starting at row 1, meaning all 10 concurrent users log in as `perfuser_001` repeatedly instead of spreading across `perfuser_001`..`perfuser_100`. Sharing the CSV cursor across the Thread Group (`Current thread group` in `setUp` and Main Thread Group) guarantees every iteration pulls a distinct user row.

---

## 7. Explain correlation to a manual tester in 1 minute (D3.7)

> "When you test an app manually in a browser, the server generates invisible dynamic values for your current session—like a one-time CSRF token inside a hidden form field, a session cookie, an auth JWT after login, or a newly created article's slug or order ID. The browser reads those from page 1 and automatically sends them back on page 2.
>
> A load-test recording only saves the static text from the day you recorded it. If you replay that tomorrow, the server issues fresh tokens and rejects your old recorded ones with 400, 401, or 404 errors. Correlation just means making the script behave like the browser: we capture the fresh value from the earlier server response using an extractor into a variable like `${token}`, pass `${token}` into the next request instead of the old recorded string, and add an assertion so any missing extraction (`NOT_FOUND`) fails loudly right away."
