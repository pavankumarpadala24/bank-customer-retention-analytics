SELECT segment, arm, COUNT(*) AS n, SUM(retained) AS retained,
       SUM(opt_out) AS opt_out, AVG(1.0*retained) AS rate
FROM customer_metrics GROUP BY segment, arm ORDER BY segment, arm;
