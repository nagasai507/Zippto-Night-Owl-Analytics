-- Official M3 business questions (SQLite).
-- order_economics contains cleaned delivered orders, with IST date and hour.
-- Launch: 2026-09-28 00:00 IST; the dataset ends on 2026-11-22.
-- Night: 00:00 <= local time < 04:00. All money is INR.
-- Negative refund_gmv is the adjustment linked to the original order.

-- Q1. How many delivered orders are there after cleaning (all 16 weeks)?
SELECT COUNT(*) AS delivered_orders
FROM order_economics
WHERE status = 'DELIVERED';

-- Q2. Net GMV (GMV minus refunds) by city since launch, ranked.
SELECT city, ROUND(SUM(gmv + refund_gmv), 2) AS net_gmv
FROM order_economics
WHERE status = 'DELIVERED' AND order_date >= '2026-09-28'
GROUP BY city
ORDER BY net_gmv DESC, city;

-- Q3. Share of orders since launch that are night orders (%).
SELECT COUNT(*) AS total_orders,
       SUM(hour BETWEEN 0 AND 3) AS night_orders,
       ROUND(100.0 * SUM(hour BETWEEN 0 AND 3) / COUNT(*), 2) AS night_pct
FROM order_economics
WHERE status = 'DELIVERED' AND order_date >= '2026-09-28';

-- Q4. Average order value (GMV) of night and of day orders since launch.
SELECT CASE WHEN hour BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END AS period,
       ROUND(AVG(gmv), 2) AS aov
FROM order_economics
WHERE status = 'DELIVERED' AND order_date >= '2026-09-28'
GROUP BY period ORDER BY period DESC;

-- Q5. On-time % (delivered within the promised minutes) for night and day orders since launch.
SELECT CASE WHEN hour BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END AS period,
       COUNT(*) AS orders, SUM(delivered_minutes <= promised_minutes) AS on_time_orders,
       ROUND(100.0 * AVG(delivered_minutes <= promised_minutes), 2) AS on_time_pct
FROM order_economics
WHERE status = 'DELIVERED' AND order_date >= '2026-09-28'
GROUP BY period ORDER BY period DESC;

-- Q6. Contribution margin per order for night and day orders since launch (net revenue after discounts, minus rider, packaging and night store cost, including store-nights with no orders).
WITH fixed AS (
    SELECT COUNT(*) * (julianday('2026-11-23') - julianday('2026-09-28'))
           * (SELECT night_store_cost_per_store_per_night_inr FROM cost_sheet) AS cost
    FROM stores WHERE LOWER(CAST(night_enabled AS TEXT)) IN ('1', 'true')
), periods AS (
    SELECT CASE WHEN hour BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END AS period,
           COUNT(*) AS orders,
           SUM(net_revenue - rider_cost_per_order - packaging_cost) AS contribution
    FROM order_economics
    WHERE status = 'DELIVERED' AND order_date >= '2026-09-28'
    GROUP BY period
)
SELECT period, ROUND((contribution - CASE WHEN period = 'Night'
       THEN (SELECT cost FROM fixed) ELSE 0 END) / orders, 2) AS margin_per_order
FROM periods ORDER BY period DESC;

-- Q7. Which city has the most negative contribution margin per night order?
WITH cost_by_city AS (
    SELECT city, COUNT(*) * (julianday('2026-11-23') - julianday('2026-09-28'))
           * (SELECT night_store_cost_per_store_per_night_inr FROM cost_sheet) AS cost
    FROM stores WHERE LOWER(CAST(night_enabled AS TEXT)) IN ('1', 'true')
    GROUP BY city
)
SELECT o.city, ROUND((SUM(o.net_revenue - o.rider_cost_per_order - o.packaging_cost)
       - c.cost) / COUNT(*), 2) AS margin_per_night_order
FROM order_economics o JOIN cost_by_city c ON o.city = c.city
WHERE o.status = 'DELIVERED' AND o.order_date >= '2026-09-28'
  AND o.hour BETWEEN 0 AND 3
GROUP BY o.city, c.cost
ORDER BY margin_per_night_order, o.city;

-- Q8. Night repeat rate: of customers with a night order since launch, what % placed 2 or more?
WITH customer_nights AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM order_economics
    WHERE status = 'DELIVERED' AND order_date >= '2026-09-28'
      AND hour BETWEEN 0 AND 3
    GROUP BY customer_id
)
SELECT COUNT(*) AS night_customers, SUM(night_orders >= 2) AS repeat_customers,
       ROUND(100.0 * AVG(night_orders >= 2), 2) AS repeat_pct
FROM customer_nights;

-- Q9. Refund rate (refunded GMV as % of GMV) for night and day orders since launch.
SELECT CASE WHEN hour BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END AS period,
       ROUND(-SUM(refund_gmv), 2) AS refunded_gmv,
       ROUND(SUM(gmv), 2) AS gross_gmv,
       ROUND(-100.0 * SUM(refund_gmv) / SUM(gmv), 2) AS refund_pct
FROM order_economics
WHERE status = 'DELIVERED' AND order_date >= '2026-09-28'
GROUP BY period ORDER BY period DESC;

-- Q10. How many duplicate order rows did you remove?
SELECT COUNT(*) - COUNT(DISTINCT order_id) AS duplicates_removed FROM orders_raw;

-- Q11. How many raw rows have timestamps in UTC?
SELECT COUNT(*) AS utc_raw_rows FROM orders_raw
WHERE UPPER(TRIM(created_at)) LIKE '%Z';

-- Q12. Experiment: night orders per assigned user in the free-delivery and control groups since launch, and the % lift.
WITH rates AS (
    SELECT a.experiment_group,
           COUNT(DISTINCT a.customer_id) AS assigned,
           COUNT(o.order_id) AS night_orders,
           1.0 * COUNT(o.order_id) / COUNT(DISTINCT a.customer_id) AS frequency
    FROM experiment_assignment a
    LEFT JOIN order_economics o ON o.customer_id = a.customer_id
      AND o.status = 'DELIVERED' AND o.order_date >= '2026-09-28'
      AND o.hour BETWEEN 0 AND 3
    GROUP BY a.experiment_group
)
SELECT experiment_group, assigned, night_orders, ROUND(frequency, 6) AS orders_per_user,
       ROUND(100.0 * (frequency / (SELECT frequency FROM rates
           WHERE experiment_group = 'control') - 1), 2) AS lift_vs_control_pct
FROM rates ORDER BY experiment_group DESC;
