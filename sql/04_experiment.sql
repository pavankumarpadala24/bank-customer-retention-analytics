SELECT arm, COUNT(*) AS n, SUM(retained) AS retained, SUM(opt_out) AS opt_out,
       AVG(1.0*first_tx) AS mean_baseline_transactions
FROM customer_metrics GROUP BY arm ORDER BY arm;
