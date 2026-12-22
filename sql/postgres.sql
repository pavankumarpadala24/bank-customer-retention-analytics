-- From the repository root run psql -X -v ON_ERROR_STOP=1 -d your_db -f sql/postgres.sql
-- Temporary objects only. CSV paths are relative to the psql client.
BEGIN;
CREATE TEMP TABLE customers(customer_id INTEGER PRIMARY KEY, signup_month TEXT NOT NULL);
CREATE TEMP TABLE assignments(customer_id INTEGER PRIMARY KEY REFERENCES customers,
    arm TEXT NOT NULL CHECK(arm IN ('control','offer')),opt_out INT NOT NULL CHECK(opt_out IN (0,1)));
CREATE TEMP TABLE transactions(customer_id INT NOT NULL REFERENCES customers,
    day_num INT NOT NULL CHECK(day_num BETWEEN 1 AND 60));
\copy customers FROM 'data/customers.csv' WITH (FORMAT csv, HEADER true)
\copy assignments FROM 'data/assignments.csv' WITH (FORMAT csv, HEADER true)
\copy transactions FROM 'data/transactions.csv' WITH (FORMAT csv, HEADER true)
CREATE INDEX tx_customer_day ON transactions(customer_id,day_num);
ANALYZE transactions;
\ir 01_customers.sql
\ir 02_cohorts.sql
\ir 03_segments.sql
\ir 04_experiment.sql
\ir 05_exercises.sql
EXPLAIN ANALYZE SELECT * FROM customer_metrics;
ROLLBACK;
