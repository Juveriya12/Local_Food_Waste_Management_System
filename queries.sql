-- queries.sql (15+ ready-to-run queries)

-- 1. Providers per city
SELECT City, COUNT(*) AS provider_count FROM Providers GROUP BY City ORDER BY provider_count DESC;

-- 2. Receivers per city
SELECT City, COUNT(*) AS receiver_count FROM Receivers GROUP BY City ORDER BY receiver_count DESC;

-- 3. Top contributing provider type by number of listings
SELECT Provider_Type, COUNT(*) AS listings_count FROM Food_Listings GROUP BY Provider_Type ORDER BY listings_count DESC;

-- 4. Contact info of providers in a specific city (use :city as param)
SELECT Name, Type, Address, Contact FROM Providers WHERE City = :city ORDER BY Name;

-- 5. Receivers with most claims
SELECT r.Receiver_ID, r.Name, COUNT(*) AS total_claims
FROM Claims c
JOIN Receivers r ON r.Receiver_ID = c.Receiver_ID
GROUP BY r.Receiver_ID, r.Name
ORDER BY total_claims DESC;

-- 6. Total quantity of food available
SELECT SUM(Quantity) AS total_quantity_available FROM Food_Listings;

-- 7. City with highest number of food listings
SELECT Location AS City, COUNT(*) AS listings_count
FROM Food_Listings
GROUP BY Location
ORDER BY listings_count DESC;

-- 8. Most commonly available food types
SELECT Food_Type, COUNT(*) AS availability_count
FROM Food_Listings
GROUP BY Food_Type
ORDER BY availability_count DESC;

-- 9. Claims made per food item
SELECT f.Food_ID, f.Food_Name, COUNT(c.Claim_ID) AS claims_count
FROM Food_Listings f
LEFT JOIN Claims c ON c.Food_ID = f.Food_ID
GROUP BY f.Food_ID, f.Food_Name
ORDER BY claims_count DESC;

-- 10. Provider with highest number of successful (Completed) claims
SELECT p.Provider_ID, p.Name, COUNT(*) AS successful_claims
FROM Claims c
JOIN Food_Listings f ON f.Food_ID = c.Food_ID
JOIN Providers p ON p.Provider_ID = f.Provider_ID
WHERE c.Status = 'Completed'
GROUP BY p.Provider_ID, p.Name
ORDER BY successful_claims DESC;

-- 11. % of claims by status
SELECT Status, ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM Claims), 2) AS pct
FROM Claims
GROUP BY Status;

-- 12. Average quantity of food claimed per receiver (assumes one claim consumes full Quantity at claim time if Completed)
SELECT r.Receiver_ID, r.Name,
       ROUND(AVG(CASE WHEN c.Status='Completed' THEN f.Quantity END),2) AS avg_quantity_completed_claims
FROM Receivers r
LEFT JOIN Claims c ON c.Receiver_ID = r.Receiver_ID
LEFT JOIN Food_Listings f ON f.Food_ID = c.Food_ID
GROUP BY r.Receiver_ID, r.Name
ORDER BY avg_quantity_completed_claims DESC;

-- 13. Most claimed meal type
SELECT f.Meal_Type, COUNT(*) AS claims_count
FROM Claims c
JOIN Food_Listings f ON f.Food_ID = c.Food_ID
GROUP BY f.Meal_Type
ORDER BY claims_count DESC;

-- 14. Total quantity of food donated by each provider
SELECT p.Provider_ID, p.Name, SUM(f.Quantity) AS total_quantity_donated
FROM Providers p
LEFT JOIN Food_Listings f ON f.Provider_ID = p.Provider_ID
GROUP BY p.Provider_ID, p.Name
ORDER BY total_quantity_donated DESC;

-- 15. Items expiring in next 2 days (useful for prioritization)
SELECT * FROM Food_Listings
WHERE DATE(Expiry_Date) <= DATE('now','+2 day')
ORDER BY Expiry_Date;

-- 16. Claim conversion rate per city (Completed claims / listings in that city)
WITH listings AS (
  SELECT Location AS City, COUNT(*) AS total_listings
  FROM Food_Listings GROUP BY Location
),
completed AS (
  SELECT f.Location AS City, COUNT(*) AS completed_claims
  FROM Claims c
  JOIN Food_Listings f ON f.Food_ID = c.Food_ID
  WHERE c.Status='Completed'
  GROUP BY f.Location
)
SELECT l.City,
       COALESCE(c.completed_claims,0) AS completed_claims,
       l.total_listings,
       ROUND(100.0 * COALESCE(c.completed_claims,0) / NULLIF(l.total_listings,0),2) AS conversion_rate_pct
FROM listings l
LEFT JOIN completed c ON c.City = l.City
ORDER BY conversion_rate_pct DESC;