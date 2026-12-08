# Distributed Testing: One Controller, Two Workers (`D6.1`)

## 1. Architecture & Rules Verified

- **Controller (`-R`):** Compiles the `.jmx` test plan, distributes the test tree and `-G` global properties to every configured worker over Java RMI, and aggregates all sample results back into one `.jtl` file (`results/R06-01_dist_50u.jtl`).
- **Workers (`jmeter -s` / `jmeter-server`):** Each worker independently executes the **full configured thread count** (`-Gusers=25` across `2` workers = **`50` concurrent users total**).
- **`-G` vs `-J`:** `-Jprop=val` applies only to the local controller JVM and is **not** forwarded to remote engines; `-Gprop=val` (global properties) sends overrides to every worker.
- **Data File Distribution Rule:** Any CSV referenced by `CSV Data Set Config` is **not** shipped automatically by RMI—every worker must hold its own copy at the exact relative/resolved path (ideally partitioned into distinct non-overlapping slices per worker so accounts don't collide).

---

## 2. Exact Commands Run (Local Loopback Two-Worker Setup)

*(With `PublicApi.dll` running in `Release` + `Production` on `https://localhost:5099`)*

**Worker 1 (Terminal 1 — ports `1099` / `4001`):**
```powershell
jmeter.bat -s -Jserver_port=1099 -Dserver_port=1099 -Jserver.rmi.localport=4001 -Dserver.rmi.localport=4001 -Jserver.rmi.ssl.disable=true -Dserver.rmi.ssl.disable=true -Djava.rmi.server.hostname=127.0.0.1 -j results\worker1.log
```

**Worker 2 (Terminal 2 — ports `1100` / `4002`):**
```powershell
jmeter.bat -s -Jserver_port=1100 -Dserver_port=1100 -Jserver.rmi.localport=4002 -Dserver.rmi.localport=4002 -Jserver.rmi.ssl.disable=true -Dserver.rmi.ssl.disable=true -Djava.rmi.server.hostname=127.0.0.1 -j results\worker2.log
```

*(Note: Using distinct `server_port` and `server.rmi.localport` per worker plus disabling RMI SSL avoids port clashes and `rmi_keystore.jks` setup on single-machine loopback tests. Calling `jmeter.bat -s -j ...` directly avoids `jmeter-server.bat` locking the same default `jmeter-server.log`.)*

**Controller (Terminal 3 — sends `25` users to each worker = `50` total users):**
```powershell
jmeter.bat -n -t scripts\eshop-api-main.jmx `
  -R 127.0.0.1:1099,127.0.0.1:1100 `
  -Jserver.rmi.ssl.disable=true -Dserver.rmi.ssl.disable=true -Djava.rmi.server.hostname=127.0.0.1 `
  -Gusers=25 -Grampup=10 -Gsteps=1 -Gduration=45 `
  -GapiUser=productmgr@microsoft.com -GapiPass=<secret> `
  -l results\R06-01_dist_50u.jtl -j results\R06-01_dist_50u.log
```

---

## 3. Observed Execution Proof (`results/R06-01_dist_50u.jtl`)

- Controller console confirmed both workers started and completed cleanly:
  - `Configuring remote engine: 127.0.0.1:1099`
  - `Configuring remote engine: 127.0.0.1:1100`
  - `Remote engines have been started:[127.0.0.1:1100, 127.0.0.1:1099]`
- **`TX_01_Authenticate` (`OnceOnly` per thread) recorded `50` samples** (`25` threads from Worker `1099` + `25` threads from Worker `1100`) instead of `25`, proving samples arrived from both workers:

| Transaction | Samples | OK | Fail |
| :--- | :---: | :---: | :---: |
| `TX_01_Authenticate` | 50 | 50 | 0 |
| `TX_02_ListCatalog` | 379 | 379 | 0 |
| `TX_03_GetItem` | 155 | 155 | 0 |
| `TX_04_CreateItem` | 92 | 92 | 0 |
| `TX_05_UpdateItem` | 87 | 87 | 0 |
| **Total rows in `.jtl`** | **1,526** | **1,526** | **0 (`0.00%`)** |

---

## 4. Self-Check

**Your CSV file exists only on the controller. What happens on the workers?**  
When the controller starts the test remotely, each worker tries to open the CSV path locally on its own disk (`FileNotFoundException` or `EOF`/missing file error in the worker log), causing `CSV Data Set Config` to fail or substitute raw unreplaced strings like `${email}` / `<EOF>`, failing every login/request on the workers. In distributed JMeter runs, CSVs must be copied to every worker beforehand (ideally split into per-worker user chunks).
