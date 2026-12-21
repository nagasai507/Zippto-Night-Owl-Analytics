-- ZIPPTO NIGHT OWL ANALYTICS
-- 03: BUSINESS QUESTIONS
-- Night Owl analysis: 28 Sep - 22 Nov 2026

-- Q1. What is Night Owl gross and adjusted GMV?
SELECT
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(adjusted_gmv), 2) AS refund_adjusted_gmv
FROM order_economics
WHERE hour BETWEEN 0 AND 3
AND order_date BETWEEN '2026-09-28' AND '2026-11-22';

-- Q2. What percentage of delivered orders occur at night?
SELECT
    ROUND(
        100.0 * SUM(CASE WHEN hour BETWEEN 0 AND 3
                         AND order_date BETWEEN '2026-09-28' AND '2026-11-22'
                         THEN 1 ELSE 0 END)
        / COUNT(*), 2
    ) AS night_order_percentage
FROM order_economics
WHERE order_date BETWEEN '2026-09-28' AND '2026-11-22';

-- Q3. How does night AOV compare with regular hours?
SELECT
    CASE WHEN hour BETWEEN 0 AND 3 THEN 'Night'
         ELSE 'Regular hours' END AS period,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS average_order_value
FROM order_economics
WHERE order_date BETWEEN '2026-09-28' AND '2026-11-22'
GROUP BY period;

-- Q4. What proportion of assigned customers purchased at night?
SELECT
    COUNT(DISTINCT a.customer_id) AS assigned_customers,
    COUNT(DISTINCT CASE WHEN e.customer_id IS NOT NULL
                        THEN a.customer_id END) AS night_buyers,
    ROUND(
        100.0 * COUNT(DISTINCT CASE WHEN e.customer_id IS NOT NULL
                                    THEN a.customer_id END)
        / COUNT(DISTINCT a.customer_id), 2
    ) AS night_purchaser_percentage
FROM experiment_assignment a
LEFT JOIN (
    SELECT DISTINCT customer_id
    FROM order_economics
    WHERE hour BETWEEN 0 AND 3
      AND order_date BETWEEN '2026-09-28' AND '2026-11-22'
) e ON a.customer_id = e.customer_id;

-- Q5. How many unique customers ordered at night?
SELECT COUNT(DISTINCT customer_id) AS active_night_customers
FROM order_economics
WHERE hour BETWEEN 0 AND 3
AND order_date BETWEEN '2026-09-28' AND '2026-11-22';

-- Q6. What is the overall repeat customer rate?
WITH customer_orders AS (
    SELECT customer_id, COUNT(*) AS order_count
    FROM order_economics
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS ordering_customers,
    SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(
        100.0 * SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END)
        / COUNT(*), 2
    ) AS repeat_customer_rate
FROM customer_orders;

-- Q7. What percentage of night deliveries were on time?
SELECT
    COUNT(*) AS night_delivered_orders,
    SUM(CASE WHEN delivered_minutes <= promised_minutes
             THEN 1 ELSE 0 END) AS on_time_orders,
    ROUND(
        100.0 * SUM(CASE WHEN delivered_minutes <= promised_minutes
                         THEN 1 ELSE 0 END)
        / COUNT(*), 2
    ) AS on_time_percentage
FROM order_economics
WHERE hour BETWEEN 0 AND 3
AND order_date BETWEEN '2026-09-28' AND '2026-11-22';

-- Q8. What is the fully loaded Night Owl contribution?
SELECT
    ROUND(SUM(variable_contribution), 2) AS variable_contribution,
    ROUND(2060800.0, 2) AS fixed_store_cost,
    ROUND(SUM(variable_contribution) - 2060800.0, 2)
        AS fully_loaded_contribution,
    ROUND((SUM(variable_contribution) - 2060800.0) / COUNT(*), 2)
        AS fully_loaded_contribution_per_order
FROM order_economics
WHERE hour BETWEEN 0 AND 3
AND order_date BETWEEN '2026-09-28' AND '2026-11-22';

-- Q9. Which city has the highest Night Owl order volume?
SELECT city, COUNT(*) AS night_orders
FROM order_economics
WHERE hour BETWEEN 0 AND 3
AND order_date BETWEEN '2026-09-28' AND '2026-11-22'
GROUP BY city
ORDER BY night_orders DESC;

-- Q10. How many night-enabled stores operate in each city?
SELECT city, COUNT(*) AS night_enabled_stores
FROM stores
WHERE night_enabled = 1
GROUP BY city
ORDER BY city;

-- Q11. What is the average night rider cost per order?
SELECT
    ROUND(AVG(rider_cost_per_order), 2) AS average_night_rider_cost
FROM order_economics
WHERE hour BETWEEN 0 AND 3
AND order_date BETWEEN '2026-09-28' AND '2026-11-22';

-- Q12. How did Night Owl order volume change weekly?
SELECT
    date(
        order_date,
        '-' || ((CAST(strftime('%w', order_date) AS INTEGER) + 6) % 7)
        || ' days'
    ) AS week_start,
    COUNT(*) AS night_orders,
    COUNT(DISTINCT customer_id) AS unique_night_customers,
    ROUND(SUM(gmv), 2) AS gross_gmv
FROM order_economics
WHERE hour BETWEEN 0 AND 3
AND order_date BETWEEN '2026-09-28' AND '2026-11-22'
GROUP BY week_start
ORDER BY week_start;