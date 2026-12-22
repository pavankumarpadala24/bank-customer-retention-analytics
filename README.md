# Bank Customer Retention Analytics

[Decision memo](Retention_Decision.pdf) · [Executed notebook](Bank_Retention_Analysis.ipynb) · [Download dashboard](https://github.com/pavankumarpadala24/bank-customer-retention-analytics/raw/refs/heads/main/Retention_Dashboard.html) · [Methods](docs/methodology.md) · [Data dictionary](docs/data-dictionary.md)

## About the project

Should a bank send a day-31 offer to every new customer who made a transaction in their first month? This portfolio project uses **Python and SQL** to evaluate a randomized A/B test with **12,000 synthetic customers** and **63,823 transactions**. It also tests whether early transaction history can predict who will become inactive.

**Recommendation — hold the rollout and test a less intrusive message.** The offer group had 277 more active customers and 41 more marketing opt-outs than the equally sized control group. The estimated gain of ₹4.85 per offer still leaves room for a loss, and the opt-out increase could exceed the bank’s limit.

All records, costs and business rules are fictional. The results describe a simulation.

## Experiment results

Each group had 6,000 customers. A customer counts as retained if they made at least one transaction in days 31–60 after signup. Differences use unrounded rates and are expressed in percentage points (pp).

| Outcome | Control | Offer | Difference | 95% confidence interval |
|---|---:|---:|---:|---:|
| Retained | 3,539 (58.98%) | 3,816 (63.60%) | +4.62 pp | +2.88 to +6.36 pp |
| Opted out of marketing | 125 (2.08%) | 166 (2.77%) | +0.68 pp | +0.13 to +1.23 pp |

Two conditions must hold before expansion.

| Decision rule | Evidence at ₹9 per offer | Result |
|---|---|---|
| Lower confidence bound on net contribution must exceed ₹0 | At ₹300 per extra retained customer, the estimated range is −₹0.37 to ₹10.07 per offer. | Hold |
| Upper confidence bound on additional opt-outs must stay below 1 pp | The upper bound reaches 1.23 pp. | Hold |

![Estimated net contribution falls as cost rises. At ₹9, the 95% interval crosses zero.](assets/chart_3.png)

**Try it in the dashboard.** Download [the HTML file](https://github.com/pavankumarpadala24/bank-customer-retention-analytics/raw/refs/heads/main/Retention_Dashboard.html) and open it locally in a browser. Under **Offer test**, leave margin at ₹300 and reduce cost from ₹9 to ₹5. Estimated net rises to ₹8.85 and the lower bound reaches ₹3.63. The opt-out limit still blocks expansion. Explore **Customer cohorts** and **Churn model** to see what targeting might change. The dashboard works offline.

## Skills demonstrated

| Skill | How the project applies it | Where to look |
|---|---|---|
| SQL and data modeling | Aggregate transactions in a CTE, join to assignments, preserve inactive customers and calculate month-over-month changes with `LAG`. | [Customer view](sql/01_customers.sql) · [Cohort query](sql/02_cohorts.sql) |
| Python and data quality | Generate seeded data with NumPy, validate IDs and event dates with pandas, and reconcile transaction totals in SQLite. | [Analysis pipeline](analysis.py) · [Validation tests](tests/test_analysis.py) |
| Experiment design and statistics | Size a two-arm test, check baseline balance, estimate lift and confidence intervals with SciPy, and test whether effects differ by segment. | [Notebook](Bank_Retention_Analysis.ipynb) · [Methods](docs/methodology.md) |
| Business analysis | Translate lift into rupees per offer and evaluate nine cost and margin scenarios against a marketing opt-out limit. | [Sensitivity table](results/economics.csv) · [Decision memo](Retention_Decision.pdf) |
| Machine learning and explainability | Fit scikit-learn logistic regression, evaluate a later cohort, bootstrap ROC-AUC, check calibration and calculate linear SHAP contributions. | [Model evaluation](docs/methodology.md#inactivity-model) · [Predictions](results/march_scores.csv) |
| Visualization and communication | Present Matplotlib figures, an interactive HTML/JavaScript dashboard and an optional Streamlit app with CSV downloads. | [Dashboard source](assets/dashboard.template.html) · [Streamlit app](app.py) |
| Testing | Check that future activity cannot change model inputs and compare dashboard decisions with saved scenarios. | [Python tests](tests/test_analysis.py) · [Node.js checks](tests/dashboard.cjs) |

## Would targeting help?

**Early activity.** Estimated lift was 6.97 pp for customers with one or two early transactions and 3.70 pp for those with three or more. The difference between lifts was 3.28 pp, with a 95% interval of −0.58 to +7.13 pp. The simulation gives both groups the same underlying offer effect. This apparent gap illustrates why subgroup differences need a separate test.

![Retention lift by early activity. The interval for the difference in lifts crosses zero.](assets/chart_2.png)

**Inactivity risk.** The model scored March controls using only data available by day 30. Its ROC-AUC was **0.531**. In the highest risk group, it predicted 49.84% inactivity and observed inactivity was 39.51%. The score provides little basis for targeting. Identifying customers who would change their behavior because of an offer requires evidence of incremental response.

**Next experiment.** Randomize a less intrusive message against a fresh control within each activity segment. Keep both rollout criteria fixed. The [sample size calculation](docs/methodology.md#follow-up-experiment) suggests about 12,281 customers per arm under the stated assumptions.

## Run the project

The [executed notebook](Bank_Retention_Analysis.ipynb) includes the simulator, SQL queries, analysis and four charts. It can run independently in Jupyter or [Google Colab](https://colab.research.google.com/github/pavankumarpadala24/bank-customer-retention-analytics/blob/main/Bank_Retention_Analysis.ipynb) without CSV uploads.

For a local run, use Python 3.12 and Git. The following commands use a macOS or Linux shell. On Windows PowerShell, replace the activation line with `.\.venv\Scripts\Activate.ps1`.

```sh
git clone https://github.com/pavankumarpadala24/bank-customer-retention-analytics.git
cd bank-customer-retention-analytics
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python analysis.py
python -m unittest discover -s tests -v
```

The script overwrites the three generated input CSVs, results and standalone dashboard. It uses in-memory SQLite and runs offline after installation. The notebook, PDF and PNGs remain saved reports for seed 41. See the [reproduction notes](docs/methodology.md#reproduction-notes) for versions and expected variation.

<details>
<summary>Run the Streamlit app or test the dashboard</summary>

The full [requirements](requirements.txt) include Streamlit. For the dashboard alone, install `python -m pip install -r requirements-app.txt` in a fresh environment. The app reads the bundled HTML and results.

```sh
python -m streamlit run app.py
```

With Node.js installed, run `node tests/dashboard.cjs` from the repository root. It checks all three tabs, the nine scenarios and reset using a simulated document. Browser layout is outside the test.

</details>

<details>
<summary>Replay the SQL in PostgreSQL</summary>

From the repository root, replace `your_db` with a development database where you can create temporary tables.

```sh
psql -X -v ON_ERROR_STOP=1 -d your_db -f sql/postgres.sql
```

The [psql script](sql/postgres.sql) imports the CSVs into temporary tables, runs the shared queries, prints an execution plan and rolls back. The primary analysis uses SQLite.

</details>

## Repository guide

| Path | Contents |
|---|---|
| [data/](data/) | Synthetic customers, random assignments and transaction events |
| [sql/](sql/) | Customer metrics, cohorts, segments, experiment totals, practice queries and PostgreSQL replay |
| [results/](results/) | Customer metrics, study summary, model scores, calibration and financial scenarios |
| [assets/](assets/) | Four figures and the dashboard template |
| [tests/](tests/) | Python and JavaScript checks |
| [docs/](docs/) | [Study design and limitations](docs/methodology.md) and [file and field definitions](docs/data-dictionary.md) |

**Author** · [Pavan Kumar Padala](https://github.com/pavankumarpadala24)
