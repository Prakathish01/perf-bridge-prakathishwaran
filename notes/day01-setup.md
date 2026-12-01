# Toolchain Setup and Verification

Verified all required tools and runtime environments for the course.

## Installed Versions

- **Java:** OpenJDK 27 (JDK 27.0.1.1) located at `C:\Program Files\Java\jdk-27.0.1.1`
- **JMeter:** Apache JMeter 5.6.3 extracted at `C:\Users\prakathishwaran.mani\Downloads\apache-jmeter-5.6.3` (no spaces) with Plugins Manager placed in `lib\ext`
- **.NET SDK:** .NET 8 SDK (8.0.424) verified via `dotnet --list-sdks` (alongside 9.0.317 and 10.0.400)
- **SSMS:** SQL Server Management Studio 22.9.2 connected to local SQL Server 2022 (`PSITOSL081`)
- **VS Code & C# Extension:** Visual Studio Code `1.148.0` with `ms-dotnettools.csharp` and `ms-dotnettools.csdevkit`
- **Git:** `2.56.0.windows.2`
- **Python:** `3.14.10` with `pandas` (`3.1.1`), `matplotlib` (`3.11.2`), and `openpyxl` (`3.1.5`)
- **Google Chrome:** `158.0.8127.89`
- **Node.js:** `v24.20.0`
- **Lighthouse CLI:** `13.6.0` installed globally via npm
- **HTTPS Certificates:** Configured and trusted via `dotnet dev-certs https --trust`

## Verification Screenshots

### JMeter Plugins Manager
Opened JMeter and confirmed Plugins Manager opens from Options menu:

![JMeter Plugins Manager](./plugins-manager.png)

### SQL Server Databases
Connected via SSMS and verified both `eShopCatalog_prakathishwaran` and `eShopIdentity_prakathishwaran` are created:

![SSMS Databases](./databases.png)

---

## Self-Check Question
**Which of these tools generates load, which observes the app, and which analyses results?**

- **Generates load:** JMeter (simulates concurrent threads, sends HTTP requests, controls think time and pacing).
- **Observes the app:** Lighthouse (observes client-side page load and frontend metrics) alongside app console logs and SQL Server Activity Monitor.
- **Analyses results:** Python (using pandas and matplotlib to crunch raw numbers and plot charts) along with JMeter's built-in HTML dashboard report.
