-- Week 1 Day 3 (D3.6) - eShopCatalog_prakathishwaran row verification
-- Server: PSITOSL081 (Windows Auth)
-- Database: eShopCatalog_prakathishwaran
-- Verified after a 10-user x 3-iteration run of scripts/day03-eshop-correlated.jmx

SELECT COUNT(*) AS TotalBaskets FROM dbo.Baskets;
SELECT COUNT(*) AS TotalBasketItems FROM dbo.BasketItems;
SELECT COUNT(*) AS TotalOrders FROM dbo.Orders;
SELECT COUNT(*) AS TotalOrderItems FROM dbo.OrderItems;

SELECT
    CASE
        WHEN BuyerId LIKE 'perf_%' THEN 'perf_thread_users'
        ELSE 'other_users'
    END AS UserGroup,
    COUNT(*) AS OrderCount
FROM dbo.Orders
GROUP BY
    CASE
        WHEN BuyerId LIKE 'perf_%' THEN 'perf_thread_users'
        ELSE 'other_users'
    END;

-- Observed output after the 10x3 run (before -> after):
-- TotalBaskets:     31 -> 31  (Checkout deletes completed baskets via DeleteBasketAsync)
-- TotalBasketItems: 31 -> 31
-- TotalOrders:      16 -> 46  (+30 orders created)
-- TotalOrderItems:  16 -> 46  (+30 order items created)
--
-- UserGroup          OrderCount
-- -----------------  ----------
-- other_users                16
-- perf_thread_users          30
