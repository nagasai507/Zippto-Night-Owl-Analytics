-- ZIPPTO NIGHT OWL ANALYTICS
-- 01: DATA QUALITY AUDIT
-- Database: zippto_analysis.db

-- 1. Raw order count
SELECT COUNT(*) AS raw_order_count
FROM orders_raw;

-- 2. Exact duplicate rows
SELECT COUNT(*) AS duplicate_rows
FROM (
    SELECT order_id, customer_id, store_id, rider_id, city,
           created_at, source_system, status, gmv, discount,
           delivery_fee, promo_code, promised_minutes,
           delivered_minutes, is_test
    FROM orders_raw
    GROUP BY order_id, customer_id, store_id, rider_id, city,
             created_at, source_system, status, gmv, discount,
             delivery_fee, promo_code, promised_minutes,
             delivered_minutes, is_test
    HAVING COUNT(*) > 1
);

-- 3. Duplicate order IDs
SELECT
    COUNT(*) AS duplicate_order_id_groups,
    SUM(order_count - 1) AS excess_order_records
FROM (
    SELECT order_id, COUNT(*) AS order_count
    FROM orders_raw
    GROUP BY order_id
    HAVING COUNT(*) > 1
);

-- 4. Order status distribution
SELECT status, COUNT(*) AS records
FROM orders_raw
GROUP BY status
ORDER BY records DESC;

-- 5. Test order count
SELECT COUNT(*) AS test_orders
FROM orders_raw
WHERE LOWER(CAST(is_test AS TEXT)) IN ('true', '1');

-- 6. Missing important values
SELECT
    SUM(CASE WHEN order_id IS NULL THEN 1 ELSE 0 END) AS missing_order_id,
    SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END) AS missing_customer_id,
    SUM(CASE WHEN city IS NULL OR TRIM(city) = '' THEN 1 ELSE 0 END) AS missing_city,
    SUM(CASE WHEN created_at IS NULL THEN 1 ELSE 0 END) AS missing_created_at,
    SUM(CASE WHEN delivered_minutes IS NULL THEN 1 ELSE 0 END) AS missing_delivery_duration
FROM orders_raw;

-- 7. City spelling variations
SELECT city, COUNT(*) AS records
FROM orders_raw
GROUP BY city
ORDER BY city;

-- 8. Negative GMV records
SELECT
    status,
    COUNT(*) AS negative_gmv_records,
    ROUND(SUM(gmv), 2) AS total_negative_gmv
FROM orders_raw
WHERE gmv < 0
GROUP BY status;

-- 9. Validated dataset row count
SELECT COUNT(*) AS validated_order_records
FROM order_economics;

-- 10. Validated dataset status distribution
SELECT status, COUNT(*) AS records
FROM order_economics
GROUP BY status
ORDER BY records DESC;
-- 11. Exact duplicate groups versus excess rows
WITH duplicate_groups AS (
    SELECT COUNT(*) AS row_count
    FROM orders_raw
    GROUP BY order_id, customer_id, store_id, rider_id, city,
             created_at, source_system, status, gmv, discount,
             delivery_fee, promo_code, promised_minutes,
             delivered_minutes, is_test
    HAVING COUNT(*) > 1
)
SELECT
    COUNT(*) AS duplicate_groups,
    SUM(row_count - 1) AS excess_duplicate_rows
FROM duplicate_groups;

-- 12. City normalization preview
SELECT
    LOWER(TRIM(city)) AS normalized_city,
    COUNT(*) AS records
FROM orders_raw
GROUP BY LOWER(TRIM(city))
ORDER BY normalized_city;
