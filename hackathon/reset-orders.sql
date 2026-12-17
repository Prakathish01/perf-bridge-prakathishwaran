-- Run in SSMS against eShopCatalog_prakathishwaran before starting the load run
DELETE FROM dbo.OrderItems  WHERE OrderId  IN (SELECT Id FROM dbo.Orders  WHERE BuyerId LIKE 'perf%@test.local');
DELETE FROM dbo.Orders      WHERE BuyerId LIKE 'perf%@test.local';
DELETE FROM dbo.BasketItems WHERE BasketId IN (SELECT Id FROM dbo.Baskets WHERE BuyerId LIKE 'perf%@test.local');
DELETE FROM dbo.Baskets     WHERE BuyerId LIKE 'perf%@test.local';

SELECT COUNT(*) AS RemainingPerfOrders FROM dbo.Orders WHERE BuyerId LIKE 'perf%@test.local';
SELECT COUNT(*) AS RemainingPerfBaskets FROM dbo.Baskets WHERE BuyerId LIKE 'perf%@test.local';
