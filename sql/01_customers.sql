-- The assignment table defines the denominator. Group before joining so each
-- person carries the same weight, including customers inactive after day 30.
CREATE TEMP VIEW customer_metrics AS
WITH activity AS (
    SELECT customer_id,
           SUM(CASE WHEN day_num <= 30 THEN 1 ELSE 0 END) AS first_tx,
           COUNT(DISTINCT CASE WHEN day_num <= 30 THEN day_num END) AS active_days,
           30 - MAX(CASE WHEN day_num <= 30 THEN day_num END) AS recency,
           SUM(CASE WHEN day_num > 30 THEN 1 ELSE 0 END) AS next_tx
    FROM transactions GROUP BY customer_id
)
SELECT a.customer_id, c.signup_month, a.arm, a.opt_out,
       t.first_tx, t.active_days, t.recency, COALESCE(t.next_tx,0) AS next_tx,
       CASE WHEN t.next_tx > 0 THEN 1 ELSE 0 END AS retained,
       CASE WHEN t.first_tx <= 2 THEN '1-2' ELSE '3+' END AS segment
FROM assignments a
JOIN customers c ON a.customer_id = c.customer_id
LEFT JOIN activity t ON t.customer_id = a.customer_id;
