-- M4: EXPERIMENT ANALYSIS
-- Experiment period: 28 Sep 2026 to 22 Nov 2026
-- Treatment: free_delivery
-- Control: control
-- All metrics use assigned customers as the denominator.

-- Q1. Randomization balance by city
SELECT
    ea.experiment_group,
    c.city,
    COUNT(*) AS assigned_customers
FROM experiment_assignment ea
JOIN customers c
    ON ea.customer_id = c.customer_id
GROUP BY ea.experiment_group, c.city
ORDER BY c.city, ea.experiment_group;


-- Q2. Customer-level experiment outcomes
WITH customer_metrics AS (
    SELECT
        ea.customer_id,
        ea.experiment_group,
        COUNT(e.order_id) AS total_orders,
        SUM(CASE WHEN e.hour BETWEEN 0 AND 3
                 THEN 1 ELSE 0 END) AS night_orders,
        COALESCE(SUM(e.variable_contribution), 0)
            AS total_contribution,
        COALESCE(SUM(CASE WHEN e.hour BETWEEN 0 AND 3
                          THEN e.variable_contribution
                          ELSE 0 END), 0)
            AS night_contribution,
        MAX(CASE WHEN e.order_id IS NOT NULL
                 THEN 1 ELSE 0 END) AS any_buyer,
        MAX(CASE WHEN e.hour BETWEEN 0 AND 3
                 THEN 1 ELSE 0 END) AS night_buyer
    FROM experiment_assignment ea
    LEFT JOIN order_economics e
        ON ea.customer_id = e.customer_id
       AND e.order_date BETWEEN '2026-09-28' AND '2026-11-22'
    GROUP BY ea.customer_id, ea.experiment_group
)
SELECT
    experiment_group,
    COUNT(*) AS assigned_customers,
    SUM(any_buyer) AS buyers,
    SUM(night_buyer) AS night_buyers,
    ROUND(100.0 * AVG(any_buyer), 3) AS overall_purchase_rate_pct,
    ROUND(100.0 * AVG(night_buyer), 3) AS night_purchase_rate_pct,
    ROUND(AVG(total_orders), 4) AS orders_per_customer,
    ROUND(AVG(night_orders), 4) AS night_orders_per_customer,
    ROUND(AVG(total_contribution), 2) AS contribution_per_customer,
    ROUND(AVG(night_contribution), 2) AS night_contribution_per_customer,
    ROUND(SUM(total_contribution) / NULLIF(SUM(total_orders), 0), 2)
        AS contribution_per_order,
    ROUND(SUM(night_contribution) / NULLIF(SUM(night_orders), 0), 2)
        AS night_contribution_per_order
FROM customer_metrics
GROUP BY experiment_group
ORDER BY experiment_group;


-- Q3. Treatment minus control: descriptive differences
WITH customer_metrics AS (
    SELECT
        ea.customer_id,
        ea.experiment_group,
        COUNT(e.order_id) AS total_orders,
        SUM(CASE WHEN e.hour BETWEEN 0 AND 3
                 THEN 1 ELSE 0 END) AS night_orders,
        COALESCE(SUM(e.variable_contribution), 0)
            AS total_contribution,
        COALESCE(SUM(CASE WHEN e.hour BETWEEN 0 AND 3
                          THEN e.variable_contribution
                          ELSE 0 END), 0)
            AS night_contribution
    FROM experiment_assignment ea
    LEFT JOIN order_economics e
        ON ea.customer_id = e.customer_id
       AND e.order_date BETWEEN '2026-09-28' AND '2026-11-22'
    GROUP BY ea.customer_id, ea.experiment_group
),
group_means AS (
    SELECT
        experiment_group,
        AVG(total_orders) AS orders_per_customer,
        AVG(night_orders) AS night_orders_per_customer,
        AVG(total_contribution) AS contribution_per_customer,
        AVG(night_contribution) AS night_contribution_per_customer
    FROM customer_metrics
    GROUP BY experiment_group
)
SELECT
    ROUND(MAX(CASE WHEN experiment_group = 'free_delivery'
                   THEN orders_per_customer END)
        - MAX(CASE WHEN experiment_group = 'control'
                   THEN orders_per_customer END), 4)
        AS total_orders_effect,
    ROUND(MAX(CASE WHEN experiment_group = 'free_delivery'
                   THEN night_orders_per_customer END)
        - MAX(CASE WHEN experiment_group = 'control'
                   THEN night_orders_per_customer END), 4)
        AS night_orders_effect,
    ROUND(MAX(CASE WHEN experiment_group = 'free_delivery'
                   THEN contribution_per_customer END)
        - MAX(CASE WHEN experiment_group = 'control'
                   THEN contribution_per_customer END), 2)
        AS total_contribution_effect,
    ROUND(MAX(CASE WHEN experiment_group = 'free_delivery'
                   THEN night_contribution_per_customer END)
        - MAX(CASE WHEN experiment_group = 'control'
                   THEN night_contribution_per_customer END), 2)
        AS night_contribution_effect
FROM group_means;


-- Q4. Signup-date balance between experiment groups
SELECT
    ea.experiment_group,
    COUNT(*) AS assigned_customers,
    ROUND(AVG(julianday(c.signup_date)), 2)
        AS average_signup_julian_day,
    MIN(c.signup_date) AS earliest_signup,
    MAX(c.signup_date) AS latest_signup
FROM experiment_assignment ea
JOIN customers c
    ON ea.customer_id = c.customer_id
GROUP BY ea.experiment_group;


-- Q5. Weekly experiment trend
-- Each week's averages include every assigned customer, including zero-order customers.
WITH weeks(week_start) AS (
    VALUES
        ('2026-09-28'),
        ('2026-10-05'),
        ('2026-10-12'),
        ('2026-10-19'),
        ('2026-10-26'),
        ('2026-11-02'),
        ('2026-11-09'),
        ('2026-11-16')
),
weekly_customer_metrics AS (
    SELECT
        w.week_start,
        ea.customer_id,
        ea.experiment_group,
        COUNT(e.order_id) AS weekly_orders,
        SUM(CASE WHEN e.hour BETWEEN 0 AND 3
                 THEN 1 ELSE 0 END) AS weekly_night_orders,
        COALESCE(SUM(CASE WHEN e.hour BETWEEN 0 AND 3
                          THEN e.variable_contribution
                          ELSE 0 END), 0)
            AS weekly_night_contribution
    FROM weeks w
    CROSS JOIN experiment_assignment ea
    LEFT JOIN order_economics e
        ON ea.customer_id = e.customer_id
       AND e.order_date >= w.week_start
       AND e.order_date < date(w.week_start, '+7 days')
    GROUP BY w.week_start, ea.customer_id, ea.experiment_group
)
SELECT
    week_start,
    experiment_group,
    COUNT(*) AS assigned_customers,
    ROUND(AVG(weekly_orders), 4) AS orders_per_customer,
    ROUND(AVG(weekly_night_orders), 4) AS night_orders_per_customer,
    ROUND(AVG(weekly_night_contribution), 2)
        AS night_contribution_per_customer
FROM weekly_customer_metrics
GROUP BY week_start, experiment_group
ORDER BY week_start, experiment_group;


-- Q6. Delivery-fee validation by experiment group
SELECT
    ea.experiment_group,
    ROUND(SUM(e.delivery_fee), 2) AS total_delivery_fees,
    ROUND(SUM(CASE WHEN e.hour BETWEEN 0 AND 3
                   THEN e.delivery_fee ELSE 0 END), 2)
        AS night_delivery_fees,
    COUNT(DISTINCT CASE WHEN e.hour BETWEEN 0 AND 3
                        AND e.delivery_fee > 0
                        THEN e.customer_id END)
        AS customers_charged_night_delivery_fee
FROM experiment_assignment ea
JOIN order_economics e
    ON ea.customer_id = e.customer_id
WHERE e.order_date BETWEEN '2026-09-28' AND '2026-11-22'
GROUP BY ea.experiment_group
ORDER BY ea.experiment_group;