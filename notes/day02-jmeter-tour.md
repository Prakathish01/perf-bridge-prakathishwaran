# JMeter Tour: Files, Folders and Toolbar

Overview of the Apache JMeter 5.6.3 installation directory (`C:\Users\prakathishwaran.mani\Downloads\apache-jmeter-5.6.3`) and GUI controls.

## 1. Key Files & Folders

- **`bin/jmeter.properties`:** The master configuration file shipped with JMeter containing all default settings; do not edit it directly because upgrades overwrite it.
- **`bin/user.properties`:** The user override configuration file read after `jmeter.properties`; custom settings belong here so upgrades never wipe out your configuration.
- **`bin/system.properties`:** JVM-level system properties (such as SSL/TLS truststores, proxy settings, and file encoding) applied before JMeter starts.
- **`bin/jmeter.log`:** The runtime log file recording startup info, errors, stack traces, and Groovy/function `__log()` messages.
- **`lib/`:** Contains JMeter's core third-party Java dependency libraries (e.g., Apache HttpClient, Jackson, Groovy runtime).
- **`lib/ext/`:** Contains JMeter component and plugin JARs (this is where `jmeter-plugins-manager-2.0.jar` and downloaded plugin JARs live).
- **`bin/templates/`:** Ready-made XML templates (such as the Recording template) accessible from **File → Templates...** in the GUI.
- **`bin/examples/`:** Sample `.jmx` test plans and sample CSV data files demonstrating built-in JMeter features.

**Why settings go in `user.properties`:** Keeping overrides in `bin/user.properties` isolates your customizations from JMeter's shipped defaults, makes them easy to track or copy across machines, and prevents JMeter version upgrades from resetting your changes.

---

## 2. Toolbar Controls & Stop vs Shutdown

- **Start (Green Play):** Starts the test plan execution including all timers and think times.
- **Start no pauses:** Starts the test plan immediately while skipping all timers—useful for quick functional debugging of correlations without waiting on think times.
- **Stop (Red Stop Sign / Octagon):** Immediately kills running virtual user threads mid-request; fast, but can leave partial/aborted HTTP connections and noisy error samples.
- **Shutdown (Yellow Stop / Hand):** Gracefully asks threads to finish their current sampler/iteration and exit cleanly. **Always prefer Shutdown over Stop** so in-flight requests complete cleanly without fake errors.
- **Clear All (Double Broom):** Clears all accumulated results from active GUI listeners (View Results Tree, Aggregate Report, etc.) before a fresh debug run.
- **Log Viewer (Yellow Warning Triangle):** Toggles the bottom log console displaying live `jmeter.log` entries and errors.
- **Templates (Page with Star):** Opens pre-built JMeter starter test plans (e.g., Recording, Building a Web Test Plan).
