# Test Case - Year-End Gift Rush (`gift-rush.jmx`)

## 1. Scope and Environment

- Scenario: 10 concurrent buyers logging in, searching gifts via Public API and Web UI, adding an item to the cart, updating quantity (1-3), checking out, verifying the order and total in My Orders, and logging out.
- Gift Filter: Mug (`CatalogTypeId = 1`), Brand = All (omit `CatalogBrandId`).
- Target App (Release build, local):
  - Web Store: `https://localhost:5001` (`ASPNETCORE_ENVIRONMENT=Docker`, using `eShopCatalog_prakathishwaran` and `eShopIdentity_prakathishwaran` on `PSITOSL081`)
  - Public API: `https://localhost:5099` (`ASPNETCORE_ENVIRONMENT=Production`, Swagger at `https://localhost:5099/swagger`)

---

## 2. Test Data

- `hackathon/users.csv`: 10 rows (`perf01@test.local` to `perf10@test.local`) with columns `email,name,quantity`. `name` matches `perfXX@test.local` because `_LoginPartial.cshtml` renders `@Context.User.Identity.Name`. `quantity` is 1-3.
- CSV Data Set Config settings: Ignore first line = True, Share mode = All threads, Recycle on EOF = True (or False, since Thread Group Loop = 1 and the transactions sit inside an Infinite Loop Controller, each thread reads 1 row once and keeps it for the whole run).
- Password: Never stored in CSV or `user.properties`. Passed at runtime via `-JtestPassword=<password>` and read with `${__P(testPassword)}`.

---

## 3. Recording Setup & Test Plan Structure (`gift-rush.jmx`)

### Step A - Record UI Flow via JMeter Recording Template
1. Start JMeter from `hackathon\`:
   ```powershell
   & "C:\Users\prakathishwaran.mani\Downloads\apache-jmeter-5.6.3\bin\jmeter.bat" -JtestPassword=<password>
   ```
2. Open **File -> Templates... -> Recording -> Create**.
3. Update **HTTP Request Defaults**: Protocol = `https`, Server = `localhost`, Port = `5001`.
4. Open **HTTP(S) Test Script Recorder**:
   - Port: `8888`
   - Target Controller: `Test Plan > Thread Group > Recording Controller`
   - Grouping: `Put each group in a new transaction controller` (optional, helps split steps cleanly)
   - URL Patterns to Exclude: click **Add suggested Excludes**
   - URL Patterns to Include: `.*localhost.*`
5. Click **Start** on the Recorder, then launch Chrome through the proxy (the loopback bypass flag is required so `localhost` goes through JMeter):
   ```powershell
   & "C:\Program Files\Google\Chrome\Application\chrome.exe" --proxy-server="127.0.0.1:8888" --proxy-bypass-list="<-loopback>" --user-data-dir="$env:TEMP\chrome-jmeter" https://localhost:5001/
   ```
   *(If Chrome rejects the HTTPS cert, import `apache-jmeter-5.6.3\bin\ApacheJMeterTemporaryRootCA.crt` under `chrome://certificate-manager` -> Installed by you -> Trusted Certificates.)*
6. In Chrome, walk through the flow once so requests appear under **Recording Controller**:
   Login (`perf01@test.local`) -> Filter catalog by `Mug` (`CatalogModel.TypesFilterApplied = 1`) -> Add item to basket -> Update qty (`[ Update ]`) -> `[ Checkout ]` -> `[ Pay Now ]` -> `My Orders` -> `Log Out`.
7. Click **Stop** on the Recorder, disable it, and save as `hackathon\gift-rush.jmx`.

### Step B - Organize Test Plan for Correlation & Load
- Test Plan level:
  - User Defined Variables: `prevOrder = NONE` (prevents uninitialized variable comparison in T07 on loop 1)
  - HTTP Cookie Manager (`Clear cookies each iteration = false`, handled explicitly via T01 Login and T08 Logout)
  - HTTP Request Defaults (`https://localhost:5001`) and HTTP Header Manager
- Thread Group:
  - Threads: 10 (1 for GUI smoke)
  - Ramp-up: 10s (1s for GUI smoke)
  - Loop Count: 1 (keeps each thread tied to its own CSV user)
  - Thread lifetime: checked, Duration = 480s, Startup delay = 0
  - Action after Sampler error: Continue
  - Add **CSV Data Set Config** (`users.csv`) and a **Loop Controller**
- Loop Controller:
  - Loop Count: Infinite (1 for GUI smoke)
  - Move the recorded Transaction Controllers from **Recording Controller** into **Loop Controller** (`T01_Login`, `T03_Search_UI`..`T08_Logout`), and add `T02_Search_API` manually right after `T01_Login`.
  - On every Transaction Controller (`T01_Login`..`T08_Logout`): check `Generate parent sample`, uncheck `Include duration of timer`.
- Think Time: Uniform Random Timer (Constant Delay Offset = 2000 ms, Random Delay Maximum = 3000 ms) between transactions.
- Disable any `View Results Tree` created by the Recording template before running the 10-user load test.

---

## 4. Transaction Steps, Correlation and Assertions

1. **T01_Login (UI)**
   - Requests: `GET /Identity/Account/Login`, then `POST /Identity/Account/Login` with `Input.Email=${email}`, `Input.Password=${__P(testPassword)}`, `__RequestVerificationToken=${loginToken}`, `Input.RememberMe=false`.
   - Correlation: Boundary Extractor `loginToken` on GET Login (`name="__RequestVerificationToken" type="hidden" value="` .. `"`).
   - Assertions: HTTP 200; Response contains `${name}` and `Log Out`.

2. **T02_Search_API**
   - Requests: `POST https://localhost:5099/api/authenticate` with `{"username":"${email}","password":"${__P(testPassword)}"}`, then `GET https://localhost:5099/api/catalog-items?CatalogTypeId=1&PageSize=50` with header `Authorization: Bearer ${apiToken}`.
   - Correlation:
     - JSON Extractor `apiToken` (`$.token`) on `/api/authenticate`
     - JSON Extractor `item` (`$.catalogItems[*]`, `Match No. = 0`) to pick a random item object
     - JSR223 PostProcessor (Groovy): parses `item` using `groovy.json.JsonSlurper`, saves `itemId`, `itemPrice`, and `expectedTotal` (`price * quantity` formatted to 2 decimals)
   - Assertions: HTTP 200; `/api/authenticate` response contains `"result":true` and a non-empty token.

3. **T03_Search_UI**
   - Request: `GET /?CatalogModel.TypesFilterApplied=1` (Mug / All).
   - Correlation: Boundary Extractor `catToken` for `__RequestVerificationToken`.
   - Assertions: HTTP 200.

4. **T04_AddCart**
   - Request: `POST /Basket` with `id=${itemId}` and `__RequestVerificationToken=${catToken}` (follows redirect to `/Basket`).
   - Correlation: Boundary Extractors on `/Basket` for `basketToken` (`__RequestVerificationToken`) and `itemId0` (`name="Items[0].Id" value="` .. `"`).
   - Assertions: HTTP 200; Response Assertion (Substring + Not) checking `Items[1].Id` is absent so the basket only has 1 item line.

5. **T05_Pay**
   - Request: `POST /Basket/Update` with `Items[0].Id=${itemId0}`, `Items[0].Quantity=${quantity}`, `updatebutton=`, `__RequestVerificationToken=${basketToken}`.
   - Assertions: HTTP 200; Response contains `$ ${expectedTotal}` to verify cart total matches `price * quantity`.

6. **T06_Checkout**
   - Requests: `GET /Basket/Checkout`, then `POST /Basket/Checkout` with `Items[0].Id=${itemId0}`, `Items[0].Quantity=${quantity}`, `__RequestVerificationToken=${checkoutToken}` (redirects to `/Basket/Success`).
   - Correlation: Boundary Extractor `checkoutToken` on GET Checkout (`__RequestVerificationToken`).
   - Assertions: HTTP 200; Response contains `Thanks for your Order!`.

7. **T07_MyOrders**
   - Request: `GET /order/my-orders` (verify row ordering during smoke test).
   - Correlation:
     - Regex Extractor `orderNumber`: `(?s).*esh-orders-items row">\s*<section[^>]*>(\d+)</section>.*?<section[^>]*>\$\s*([\d,]+\.\d{2})</section>` (`Template = $1$`, `Match No. = 1` -> `orderNumber` in group 1, total in `orderNumber_g2`).
     - Boundary Extractor `logoutToken` for `__RequestVerificationToken`.
   - Assertions:
     - Response Assertion on JMeter variable `orderNumber` (Not + Equals): `${prevOrder}` (confirms a new order was created)
     - Response Assertion on JMeter variable `orderNumber_g2` (Substring): `${expectedTotal}`

8. **T08_Logout**
   - Pre-Processor: User Parameters saving `prevOrder = ${orderNumber}` before logging out.
   - Request: `POST /Identity/Account/Logout` with `__RequestVerificationToken=${logoutToken}`.
   - Assertions: HTTP 200.

Post-processors used across the plan: Boundary Extractor (`loginToken`, `catToken`, `basketToken`, `checkoutToken`, `logoutToken`, `itemId0`), JSON Extractor (`apiToken`, `item`), JSR223 PostProcessor (`expectedTotal`), and Regex Extractor (`orderNumber`, `orderNumber_g2`).

---

## 5. Pass / Fail Criteria

- p90 <= 2000 ms for all transactions T01-T08
- Error rate: 0.0% on T05 and T06; < 1.0% on T01-T04, T07, T08
- PerfMon: CPU < 80% sustained, Available Memory >= 1,024 MB
- Data integrity: JMeter T06 passed count == SQL new orders per user, 0 empty orders, 0 leftover basket items, and `SUM(oi.UnitPrice * oi.Units) == dbo.Catalog.Price * users.csv quantity`

---

## 6. How to Run

1. **GUI Smoke Test (1 user, 1 loop, View Results Tree enabled):**
   ```powershell
   & "C:\Users\prakathishwaran.mani\Downloads\apache-jmeter-5.6.3\bin\jmeter.bat" -t hackathon\gift-rush.jmx -JtestPassword=<password>
   ```
   Verify all assertions pass, `orderNumber` updates from `NONE`, and 1 matching order shows up in My Orders and SQL. Disable `View Results Tree` and switch Loop Count back to Infinite after.

2. **Non-GUI 10-User Load Test (10s ramp, 480s duration):**
   ```powershell
   jmeter -n -f -t gift-rush.jmx -JtestPassword=<password> -Jsample_variables=email,orderNumber,expectedTotal -l results.jtl -e -o report
   ```

3. **Batch Script (`hackathon/run-test.cmd`):**
   ```cmd
   @echo off
   C:\Users\prakathishwaran.mani\Downloads\apache-jmeter-5.6.3\bin\jmeter.bat -n -f -t gift-rush.jmx -JtestPassword=%1 -Jsample_variables=email,orderNumber,expectedTotal -l results.jtl -e -o report
   ```
   Run from `hackathon\`:
   ```powershell
   .\run-test.cmd <password>
   ```

---

## 7. Data Verification Plan (`data-check.sql` + `results.jtl`)

1. Run `reset-orders.sql` in SSMS (`eShopCatalog_prakathishwaran`) before starting the load run and note `@StartTime`.
2. Start PerfMon (480s, `Processor(_Total)\% Processor Time` and `Memory\Available MBytes`) at the same time as `.\run-test.cmd <password>`.
3. After the run, execute `data-check.sql` in SSMS to inspect orders created since `@StartTime` per `BuyerId` (`perf01`-`perf10`), joining `dbo.Orders`, `dbo.OrderItems`, and `dbo.Catalog` to check:
   - Order count per user
   - Total units per order against `users.csv`
   - `SUM(oi.UnitPrice * oi.Units)` against `dbo.Catalog.Price * oi.Units`
   - Zero orders without line items and zero leftover `dbo.BasketItems`
4. Cross-check user by user using the `email` column in `results.jtl` (successful `T06_Checkout` samples vs SQL orders and totals) and record both tables in `run-log.md`.
