-- ZIPPTO NIGHT OWL ANALYTICS
-- 02: UNIT ECONOMICS

-- 1. Contribution by hour band
SELECT
    hour_band,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(adjusted_gmv), 2) AS adjusted_gmv,
    ROUND(SUM(net_revenue), 2) AS net_revenue,
    ROUND(SUM(rider_cost_per_order), 2) AS rider_cost,
    ROUND(SUM(packaging_cost), 2) AS packaging_cost,
    ROUND(SUM(variable_contribution), 2) AS variable_contribution,
    ROUND(AVG(variable_contribution), 2) AS contribution_per_order
FROM order_economics
GROUP BY hour_band
ORDER BY
    CASE hour_band
        WHEN 'Night' THEN 1
        WHEN 'Early morning' THEN 2
        WHEN 'Morning' THEN 3
        WHEN 'Afternoon' THEN 4
        WHEN 'Evening' THEN 5
        WHEN 'Late evening' THEN 6
    END;

-- 2. Night contribution by city
SELECT
    city,
    COUNT(*) AS night_orders,
    ROUND(SUM(net_revenue), 2) AS net_revenue,
    ROUND(SUM(variable_contribution), 2) AS variable_contribution,
    ROUND(AVG(variable_contribution), 2) AS variable_contribution_per_order
FROM order_economics
WHERE hour BETWEEN 0 AND 3
  AND order_date BETWEEN '2026-09-28' AND '2026-11-22'
GROUP BY city
ORDER BY night_orders DESC;

-- 3. Overall Night Owl variable contribution
SELECT
    COUNT(*) AS night_orders,
    ROUND(SUM(adjusted_gmv), 2) AS adjusted_gmv,
    ROUND(SUM(net_revenue), 2) AS net_revenue,
    ROUND(SUM(rider_cost_per_order), 2) AS rider_cost,
    ROUND(SUM(packaging_cost), 2) AS packaging_cost,
    ROUND(SUM(variable_contribution), 2) AS variable_contribution,
    ROUND(AVG(variable_contribution), 2) AS variable_contribution_per_order
FROM order_economics
WHERE hour BETWEEN 0 AND 3
  AND order_date BETWEEN '2026-09-28' AND '2026-11-22';

-- 4. Fully loaded Night Owl profitability
-- Fixed cost: 16 night-enabled stores x 56 nights x Rs. 2,300.
WITH night_variable AS (
    SELECT
        COUNT(*) AS night_orders,
        SUM(variable_contribution) AS variable_contribution
    FROM order_economics
    WHERE hour BETWEEN 0 AND 3
      AND order_date BETWEEN '2026-09-28' AND '2026-11-22'
),
fixed_cost AS (
    SELECT
        COUNT(*) * 56 * (
            SELECT night_store_cost_per_store_per_night_inr
            FROM cost_sheet
        ) AS total_fixed_cost
    FROM stores
    WHERE night_enabled = 1
)
SELECT
    night_orders,
    ROUND(variable_contribution, 2) AS variable_contribution,
    ROUND(total_fixed_cost, 2) AS fixed_store_cost,
    ROUND(variable_contribution - total_fixed_cost, 2) AS fully_loaded_contribution,
    ROUND(
        (variable_contribution - total_fixed_cost) / night_orders,
        2
    ) AS fully_loaded_contribution_per_order
FROM night_variable
CROSS JOIN fixed_cost;

-- 5. Fixed store cost allocation by city
WITH night_orders AS (
    SELECT city, COUNT(*) AS order_count
    FROM order_economics
    WHERE hour BETWEEN 0 AND 3
      AND order_date BETWEEN '2026-09-28' AND '2026-11-22'
    GROUP BY city
),
city_stores AS (
    SELECT city, COUNT(*) AS store_count
    FROM stores
    WHERE night_enabled = 1
    GROUP BY city
)
SELECT
    n.city,
    n.order_count,
    s.store_count,
    ROUND(
        s.store_count * 56 * (
            SELECT night_store_cost_per_store_per_night_inr
            FROM cost_sheet
        ), 2
    ) AS allocated_fixed_cost
FROM night_orders n
JOIN city_stores s ON n.city = s.city
ORDER BY n.city;