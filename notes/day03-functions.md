# Variables, Properties, and JMeter Functions (D3.1)

Notes from building and running `scripts/day03-functions-lab.jmx` against `TodoApi` (`http://127.0.0.1:5050`). The lab tests the difference between thread-local JMeter variables and global properties, verifies CLI overrides with `-J`, and exercises all 13 core JMeter functions in one working plan.

## 1. JMeter Variables vs. Properties

Picking between a variable and a property comes down to scope and lifecycle:

| Feature | JMeter Variable (`${var}`) | JMeter Property (`${__P(prop,default)}`) |
|---|---|---|
| Scope | Private to a single virtual user (thread) | Global across the entire JVM / Test Plan (shared by all Thread Groups) |
| Typical use | Extracted tokens (`${token}`), article slugs (`${slug}`), CSV row values, per-thread names | Load profile parameters (`users`, `loops`, `rampup`, `host`, `port`), cross-Thread-Group handoffs (`setUp` to main) |
| Set from CLI? | No (`-J` only sets properties) | Yes (`-Jusers=5` locally, `-Gusers=5` in distributed mode) |
| Read syntax | `${varName}` or `vars.get('varName')` | `${__P(name,default)}` or `${__property(name,,default)}` or `props.get('name')` |

### Scoping Trap Observed During Testing
In JMeter, `User Defined Variables` (`Arguments`) at Test Plan or Thread Group level evaluates function calls **once at test startup**. When `${__RandomString(...)}` was initially placed inside `Arguments`, every virtual user received the exact same random string instead of distinct names. Switching per-thread dynamic generators (`todoName`, `randSuffix`) into `User Parameters` with **Update Once Per Iteration** (`per_iteration=true`) ensured each thread generated its own unique random Todo title cleanly. Conversely, placing `User Parameters` with `per_iteration=false` directly under a Thread Group causes it to run before **every sampler** in scope, which would overwrite values mid-flow unless intentionally desired.

---

## 2. Functions Exercised in `scripts/day03-functions-lab.jmx`

Every required function appears at least once across the Thread Group settings, `User Parameters`, HTTP samplers, and Groovy/log calls:

1. **`${__P(users,1)}`** - Used in the Thread Group thread count (`ThreadGroup.num_threads`). Reads the `users` property with a default of `1` so `-Jusers=5` from the CLI scales the test without editing the `.jmx` file.
2. **`${__property(users,,1)}`** - Used inside the JSON payload sent to `POST /todoitems` and `POST /lab/echo` to confirm what global property value the running thread actually received.
3. **`${__setProperty(lastTodo,${todoName},)}`** - Stores the thread's generated `${todoName}` into a global JMeter property so later steps or another Thread Group could inspect it.
4. **`${__V(item_${idx})}`** - Evaluates dynamic/nested variable names. When `idx` holds `1`, `__V(item_${idx})` resolves `${item_1}` instead of stopping at the literal string.
5. **`${__time(yyyy-MM-dd HH:mm:ss,)}`** - Generates a formatted current timestamp for request bodies and audit fields.
6. **`${__Random(100,999,)}`** - Produces a random 3-digit integer appended to Todo names for variation.
7. **`${__RandomString(8,abcdefghijklmnopqrstuvwxyz,)}`** - Generates an 8-character lowercase string used to build distinct `Todo_<random>_<num>` item titles across threads.
8. **`${__UUID()}`** - Generates a standard RFC-4122 UUID per execution (ideal for idempotency keys or correlation IDs in request headers/bodies).
9. **`${__threadNum}`** - Returns the active virtual user number (`1` through `5` when run with `-Jusers=5`). Useful in logs and per-user data tags.
10. **`${__counter(TRUE,)}`** - Thread-local incrementing counter starting at `1` (`FALSE` makes it global across all threads). Useful for tracking iteration count inside a thread.
11. **`${__CSVRead(data/users.csv,0)}` / `${__CSVRead(data/users.csv,next)}`** - Reads column `0` (`username`) directly from `data/users.csv` and advances the file pointer for lightweight function-based reads (for full load tests, `CSV Data Set Config` is preferred over `__CSVRead`).
12. **`${__groovy('T' + vars.get('idx') + '_ok')}`** - Executes an inline Apache Groovy expression against `vars`, `props`, or standard Java/Groovy APIs without needing a full `JSR223` element.
13. **`${__log(Thread ${__threadNum} created ${todoName})}`** - Writes a diagnostic line directly to `jmeter.log` (`results/day03-functions.log`) during non-GUI execution so function output can be verified without enabling `View Results Tree`.

---

## 3. CLI Verification (`-Jusers=5`)

Command executed against live `TodoApi` (`Release` build, `http://127.0.0.1:5050`):

```bash
jmeter -n -t scripts/day03-functions-lab.jmx -l results/day03-functions.jtl -j results/day03-functions.log -Jusers=5
```

Observed results:
- **Thread Group override:** `users` switched cleanly from default `1` to `5` threads (`5` threads × `3` samplers = **15 total top-level samples**, **0% errors**, **`286.5 ms`** average response time).
- **Unique Todo items created (`TodoApi` in-memory store):** 5 distinct items created across the 5 threads (`Todo_xikjyvpz_262`, `Todo_dwfnzlcx_605`, `Todo_mizaadjk_503`, `Todo_gdttwpsr_149`, `Todo_jfezirgd_585`).
- **Log verification:** All 5 `__log(...)` lines appeared in `results/day03-functions.log` with thread numbers `1` through `5` and matching generated names.

---

## 4. Self-Check

**Variable or property for the user count - which, and why?**

Use a **property** (`${__P(users,1)}`). Thread count controls the entire Thread Group rather than a single virtual user's request payload, and JMeter CLI `-Jusers=5` sets global properties before the Thread Group initializes. A JMeter variable (`${users}`) lives inside an individual thread's context after startup and cannot be overridden cleanly from the command line without editing the `.jmx` file.
