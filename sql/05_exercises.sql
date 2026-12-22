-- Five introductory questions from the project brief.
SELECT COUNT(DISTINCT customer_id) AS unique_customers FROM transactions;
SELECT SUM(opt_out) AS marketing_opt_outs FROM assignments;
SELECT signup_month, COUNT(*) AS signups FROM customers
 GROUP BY signup_month ORDER BY signups DESC, signup_month LIMIT 1;
SELECT AVG(1.0*(first_tx+next_tx)) AS avg_transactions FROM customer_metrics;
SELECT COUNT(*) AS over_five FROM customer_metrics WHERE first_tx+next_tx > 5;
