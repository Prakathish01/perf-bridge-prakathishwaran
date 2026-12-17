-- Run in SSMS against eShopCatalog_prakathishwaran after the load test
-- Update @StartTime to the START_TIME printed when launching .\run-test.cmd
DECLARE @StartTime datetimeoffset = '2026-12-17 18:00:00 +05:30';

-- 1. User-by-user order count, units, and computed total
SELECT
    o.BuyerId,
    COUNT(DISTINCT o.Id) AS SqlOrdersCount,
    SUM(oi.Units) AS TotalUnitsOrdered,
    SUM(oi.UnitPrice * oi.Units) AS SqlRevenueTotal
FROM dbo.Orders o
INNER JOIN dbo.OrderItems oi ON o.Id = oi.OrderId
WHERE o.BuyerId LIKE 'perf%@test.local'
  AND o.OrderDate >= @StartTime
GROUP BY o.BuyerId
ORDER BY o.BuyerId;

-- 2. Price x Quantity accuracy vs dbo.Catalog.Price (must return 0 rows)
SELECT
    o.Id AS OrderId,
    o.BuyerId,
    oi.CatalogItemId,
    oi.UnitPrice AS PaidUnitPrice,
    c.Price AS CatalogUnitPrice,
    oi.Units AS Quantity,
    (oi.UnitPrice * oi.Units) AS ComputedOrderTotal
FROM dbo.Orders o
INNER JOIN dbo.OrderItems oi ON o.Id = oi.OrderId
LEFT JOIN dbo.Catalog c ON oi.CatalogItemId = c.Id
WHERE o.BuyerId LIKE 'perf%@test.local'
  AND o.OrderDate >= @StartTime
  AND (oi.UnitPrice <> c.Price OR c.Id IS NULL);

-- 3. Any orders missing line items (must return 0 rows)
SELECT o.Id AS ZeroItemOrderId, o.BuyerId
FROM dbo.Orders o
LEFT JOIN dbo.OrderItems oi ON o.Id = oi.OrderId
WHERE o.BuyerId LIKE 'perf%@test.local'
  AND o.OrderDate >= @StartTime
GROUP BY o.Id, o.BuyerId
HAVING COUNT(oi.Id) = 0;

-- 4. Any leftover basket items after run (must return 0 rows)
SELECT b.BuyerId, COUNT(bi.Id) AS LeftoverBasketItems
FROM dbo.Baskets b
INNER JOIN dbo.BasketItems bi ON b.Id = bi.BasketId
WHERE b.BuyerId LIKE 'perf%@test.local'
GROUP BY b.BuyerId;
