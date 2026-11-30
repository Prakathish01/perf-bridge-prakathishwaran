USE [eShopCatalog_prakathishwaran];
GO

-- 1. Check if basket exists for the buyer
SELECT 
    b.Id AS BasketId,
    b.BuyerId,
    COUNT(bi.Id) AS TotalItemsCount,
    ISNULL(SUM(bi.Quantity), 0) AS TotalQuantity
FROM [dbo].[Baskets] b
LEFT JOIN [dbo].[BasketItems] bi ON b.Id = bi.BasketId
GROUP BY b.Id, b.BuyerId;

-- 2. Detailed basket items with item names from Catalog
SELECT 
    bi.Id AS BasketItemId,
    bi.BasketId,
    bi.CatalogItemId,
    c.Name AS ItemName,
    bi.UnitPrice,
    bi.Quantity
FROM [dbo].[BasketItems] bi
INNER JOIN [dbo].[Catalog] c ON bi.CatalogItemId = c.Id;
GO
