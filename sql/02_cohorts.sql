-- All rates are fractions. The first cohort has no previous month.
WITH rates AS (
 SELECT signup_month, arm, COUNT(*) AS customers, AVG(1.0*retained) AS retention
 FROM customer_metrics GROUP BY signup_month, arm
)
SELECT *, 100*(retention - LAG(retention) OVER
 (PARTITION BY arm ORDER BY signup_month)) AS change_pp
FROM rates ORDER BY arm, signup_month;
