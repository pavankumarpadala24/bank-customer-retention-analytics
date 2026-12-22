# Data dictionary

[Project overview](../README.md) · [Study design](methodology.md) · [Python pipeline](../analysis.py)

The dataset is synthetic. Row counts refer to the bundled run with seed 41. Days are relative to each customer’s signup. Rates in the CSVs and JSON are fractions unless a column explicitly uses percentage points (pp). Currency amounts are Indian rupees.

## Source tables

| File | Rows | Fields and meaning |
|---|---:|---|
| [customers.csv](../data/customers.csv) | 12,000 | `customer_id` is a unique integer. `signup_month` is the January, February or March 2026 cohort in YYYY-MM format. |
| [assignments.csv](../data/assignments.csv) | 12,000 | One row per `customer_id`. `arm` is `control` or `offer`. `opt_out` is 1 if the customer opted out of marketing in days 31–60 and 0 otherwise. |
| [transactions.csv](../data/transactions.csv) | 63,823 | Each row is one transaction for a `customer_id` on `day_num` from 1 to 60. Multiple events per customer per day are valid. |

The first two tables join one-to-one on `customer_id`. Transactions join many-to-one to customers. Aggregate the events before computing customer-level rates. A person who makes ten purchases should count once in the experiment.

## Customer metrics

[01_customers.sql](../sql/01_customers.sql) produces [customer_metrics.csv](../results/customer_metrics.csv) with one row per randomized customer. It carries forward `customer_id`, `signup_month`, `arm` and `opt_out` and derives the following fields.

| Field | Definition | Use |
|---|---|---|
| `first_tx` | Number of transactions in days 1–30 | Model input and segment definition |
| `active_days` | Number of distinct transaction days in days 1–30 | Model input |
| `recency` | 30 minus the most recent transaction day in days 1–30 | Model input, 0 to 29 days |
| `segment` | `1-2` for one or two early transactions, `3+` for at least three | Exploratory comparison |
| `next_tx` | Number of transactions in days 31–60 | Follow-up outcome |
| `retained` | 1 if `next_tx` exceeds zero, otherwise 0 | Primary trial outcome |

For example, a customer transacting on days 4, 4 and 28 and never again has three early transactions, two active days and two days of recency. They belong to `3+` and contribute a zero to retention. Their three model inputs are available before the offer.

## Experiment and business results

| Output | Unit | Fields |
|---|---|---|
| [02_cohorts.csv](../results/02_cohorts.csv) | Six month and arm combinations | `signup_month`, `arm`, `customers`, `retention` and `change_pp`. Change compares consecutive months within an arm. January has no previous cohort. |
| [03_segments.csv](../results/03_segments.csv) | Four segment and arm combinations | `segment`, `arm`, group size `n`, counts `retained` and `opt_out`, and retention fraction `rate`. |
| [04_experiment.csv](../results/04_experiment.csv) | Two trial arms | `arm`, `n`, counts `retained` and `opt_out`, and `mean_baseline_transactions` for the balance check. |
| [economics.csv](../results/economics.csv) | Nine cost and margin combinations | `cost` per offer, `margin` per additional retained customer, `lo`, `net` and `hi` in rupees per offer, `break_even` as a lift fraction and `passes` for both rollout conditions. |
| [exercises.csv](../results/exercises.csv) | One summary row | [Five SQL exercises](../sql/05_exercises.sql) report distinct customers, opt-outs, the largest signup cohort and its size, average transactions and customers with more than five transactions. |
| [plan.csv](../results/plan.csv) | SQLite query plan steps | `id` and `parent` identify the plan hierarchy. `notused` is a SQLite placeholder. `detail` describes each operation. Plans may vary by SQLite version. |

In summary tables, `retained` and `opt_out` are counts. Divide by `n` to recover group rates. To combine segments, add the counts and denominators first.

## Model results

[March scores](../results/march_scores.csv) contain 2,031 March controls. Each row includes `customer_id`, the three baseline inputs and the following columns.

| Field | Meaning |
|---|---|
| `inactive` | Observed outcome, equal to 1 minus `retained` |
| `risk` | Predicted probability of inactivity without an offer |
| `shap_first_tx`, `shap_active_days`, `shap_recency` | Signed feature contributions to predicted log-odds of inactivity, relative to January control means |

[Calibration](../results/calibration.csv) groups predictions from lowest to highest risk. Each row reports the group size `n`, mean prediction `forecast` and observed inactivity fraction `actual`. Tied predictions stay together, so group sizes can differ.

## Study summary and dashboard

[study.json](../results/study.json) supplies the values embedded in the [dashboard template](../assets/dashboard.template.html) when the analysis runs.

- `retention`, `optout` and `segments` contain rates, offer-minus-control differences, standard errors, confidence limits and p-values. `n0` and `n1` are control and offer denominators. `x0` and `x1` are outcome counts.
- `interaction` compares the lift in the lower activity segment with the lift in the higher activity segment.
- `economics` describes the default ₹9 cost and ₹300 margin. `planned_per_arm` sizes the initial test against zero lift. The follow-up design is calculated separately in the [notebook](../Bank_Retention_Analysis.ipynb).
- `baseline_smd` compares pre-offer transaction counts. `cohorts` holds the monthly rates. `audit` records source checks.
- `model` holds sample sizes, observed rates, performance metrics, calibration groups, coefficients and attribution summaries. The order of `features` matches `train_mean`, `coef_raw` and `mean_abs_shap`.
