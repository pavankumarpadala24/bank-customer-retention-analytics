# Should a bank expand its retention offer?

**Hold the rollout and test a less intrusive message.** In this synthetic randomized trial, 277 more people stayed active in the offer group than in the equally sized control group. The expected gain of ₹4.85 per offer still allows a small loss. The data also leave open an increase in marketing opt-outs above the bank's tolerance.

This is an independent portfolio simulation. All customer records, financial assumptions and business rules are fictional. There is no connection to a bank's systems or customers.

## Start here

1. Open [the one-page memo](Retention_Decision.pdf) for the recommendation.
2. Open [the dashboard](Retention_Dashboard.html) in a browser after extracting the ZIP. It works offline. Move the cost from ₹9 to ₹5. The financial test passes, yet the opt-out limit still blocks expansion.
3. Open [the executed notebook](Bank_Retention_Analysis.ipynb) in Colab or Jupyter. It contains the complete Python and SQL analysis, including four charts. It can run on its own with no CSV uploads.
4. Review [the SQL](sql/) and [tests](tests/) to see how each customer is counted once and future activity is excluded from the prediction features.

## What the experiment showed

| Outcome | Control, n = 6,000 | Offer, n = 6,000 | Difference | 95% interval |
|---|---:|---:|---:|---:|
| Active in days 31–60 | 3,539 (58.98%) | 3,816 (63.60%) | +4.62 pp | +2.88 to +6.36 pp |
| Marketing opt-outs | 125 (2.08%) | 166 (2.77%) | +0.68 pp | +0.13 to +1.23 pp |

Differences use unrounded rates. A percentage point (pp) is the difference between two percentages. The randomized unit is one customer. Every eligible customer made a transaction in days 1–30. Assignment occurred at the start of day 31, and all customers were observed through day 60. An inactive customer stays in the denominator.

Two-sided pooled proportion tests give p = 0.000000209 for retention and p = 0.015 for opt-outs. Unpooled standard errors give separate 95% confidence intervals. The baseline transaction count standardized mean difference was −0.016. A baseline of 60%, a minimum detectable effect of 3 pp, 80% power and a 5% significance level give about 4,129 customers per arm for the test against zero lift.

### Economics

Each offer costs ₹9. Each additional retained customer contributes an assumed ₹300 within the measurement period. Break-even lift is 9 / 300 = 3 pp. The lower confidence bound of 2.88 pp falls short. The resulting interval is −₹0.37 to ₹10.07 per offer. Net contribution across the 6,000 offers is estimated at ₹29,100. The model holds costs, margins and response behavior fixed and excludes long-term opt-out costs.

![Effect of cost on estimated return](assets/chart_3.png)

The rule requires a positive lower bound on net contribution and an opt-out upper bound below 1 pp. All nine scenarios in [the sensitivity table](results/economics.csv) fail at least one requirement.

### Who responds?

![Differences in 30-day retention lift](assets/chart_2.png)

Low-activity customers had an estimated lift of 6.97 pp compared with 3.70 pp for those with at least three early transactions. The difference in lifts was 3.28 pp (95% interval −0.58 to 7.13, p = 0.096). A follow-up trial should check this exploratory result. The generator deliberately assigns the same true offer effect to both groups, so the apparent difference illustrates sampling noise.

### Can a risk score help?

The logistic model uses transaction count, distinct active days and recency at day 30. It trains on 1,994 January controls and tests on 2,031 March controls. February creates a cohort gap. Only relative days and signup months are available, so this split does not reproduce live scoring dates.

| March control metric | Result |
|---|---:|
| ROC-AUC, 400 customer bootstrap samples with fixed model | 0.531 (0.503–0.558) |
| Average precision | 0.407 |
| Inactivity prevalence | 0.387 |
| Model Brier score, lower is better | 0.23939 |
| Constant January-rate Brier score | 0.23937 |

![March calibration and linear SHAP contributions](assets/chart_4.png)

**Do not target with this score.** The highest predicted risk group had 49.84% predicted inactivity and 39.51% observed inactivity. Risk ranking is weak. Even a well-calibrated risk model would need separate evidence of incremental response. Per-customer contributions in [the scoring output](results/march_scores.csv) use exact linear interventional SHAP on the log-odds scale. Correlated inputs complicate feature interpretation. The model uses no protected or personal attributes.

### Follow-up trial

Compare a less intrusive offer against a fresh control, stratifying randomization by early activity. Keep the decision rules fixed. Under hypothetical retention of 60% vs 65% and opt-outs of 2% vs 2.3%, the notebook estimates about 12,281 customers per arm before attrition. This normal approximation targets 90% marginal power for each criterion, with at least 80% joint power by the union bound under the planning assumptions. Simulate the design before relying on it and size a confirmatory segment test separately.

## Reproduce locally

Python 3.12 is recommended. The analysis was run with NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0, scikit-learn 1.8.0 and Matplotlib 3.10.8. Start in the extracted project directory. Create an isolated Python environment and activate it for your operating system, then run the following commands.

```sh
python -m pip install -r requirements.txt
python analysis.py
python -m unittest discover -s tests -v
```

The script regenerates the three synthetic CSVs in `data/`, analytical tables and JSON in `results/`, and the standalone HTML file. It overwrites those generated outputs. The notebook, memo and PNGs are saved reports for seed 41. Rerun the notebook to explore different assumptions. The SQL uses SQLite in memory. The script creates no persistent database and makes no network calls.

To test dashboard calculations with Node.js, run `node tests/dashboard.cjs`. This checks the inline script using a simulated document. It does not test the browser layout.

### Optional Streamlit interface

```sh
python -m pip install -r requirements-app.txt
python -m streamlit run app.py
```

The wrapper embeds the same offline dashboard and adds CSV downloads. It can run from the supplied results without installing the analysis packages.

### Optional PostgreSQL replay

From the project root, point psql at a development database where you can create temporary tables. Replace `your_db` with its name.

```sh
psql -X -v ON_ERROR_STOP=1 -d your_db -f sql/postgres.sql
```

The script imports the three CSVs into temporary tables, runs the shared queries and prints the execution plan before rolling back. The core analysis was tested using SQLite. PostgreSQL and the optional Streamlit wrapper were not run in the build environment.

## Data guide

| File | Unit and fields |
|---|---|
| data/customers.csv | One row per synthetic customer. customer_id is a unique integer and signup_month is a 2026 cohort. |
| data/assignments.csv | One row per customer. arm is control or offer. opt_out is a binary outcome in days 31–60. |
| data/transactions.csv | One event per row with customer_id and relative day_num. Multiple transactions on the same day are valid. |
| results/customer_metrics.csv | One row per person with first_tx, active_days, recency measured at day 30, next_tx in days 31–60, retained and pre-offer segment. |
| results/02_cohorts.csv | Monthly retention fractions and change from the previous cohort in pp. The first month has no comparison. |
| results/03_segments.csv, 04_experiment.csv | Counts by activity segment and assignment, plus the full trial totals. |
| results/study.json | Experiment effects, model parameters, checks and summary statistics. Rate effects are fractions. |
| results/calibration.csv, march_scores.csv | March control risk groups, observed outcomes and individual scores. |
| results/exercises.csv, plan.csv | First five SQL answers and SQLite's execution plan. |

### Limits of the study

The data generator uses assignment, signup month and early activity to determine retention probabilities. It omits many factors that influence real behavior. A 30-day pause does not imply permanent account closure. Same-day purchases lack individual event IDs. The check retains 3,083 additional same-day events because repeats are valid in the simulation. Results cannot estimate the performance of a real bank or campaign.
