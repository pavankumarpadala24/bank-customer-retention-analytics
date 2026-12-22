# Study design and interpretation

[Project overview](../README.md) · [Data dictionary](data-dictionary.md) · [Analysis code](../analysis.py) · [Full results](../results/study.json)

## Who enters the experiment?

The simulation follows 12,000 customers who signed up in January, February or March 2026. Each person made at least one transaction in their first 30 days. The study therefore covers customers who activated early. It cannot answer how to engage people who never made a first transaction.

| When | What happens | What the analysis uses |
|---|---|---|
| Days 1–30 | Observe transactions | Count transactions and distinct active days, measure days since the last transaction and define activity segments. |
| Start of day 31 | Randomly allocate 6,000 customers to each arm | Compare customers assigned to the offer with those assigned to control. |
| Days 31–60 | Observe activity and marketing opt-outs | Count anyone with at least one transaction as retained. Keep every assigned customer in the denominator. |

The [simulator](../analysis.py) draws a signup month, a balanced random assignment and a baseline transaction count of one plus a Poisson draw with mean 2.5. Retention probability starts at 54%. It increases by 2.2 percentage points (pp) for each month after January, 8 pp for at least four early transactions and 4.1 pp for the offer. The opt-out probability is 2.3% in control and 2.5% with the offer.

Those inputs define the simulation. The realized differences in one sample can depart from them. The analysis uses the observed sample to make the decision.

## From events to customers

The pipeline checks for missing values, unmatched IDs, duplicate assignments, invalid days, incorrect allocation and absent baseline activity. It retains 3,083 additional same-day transactions because customers can transact repeatedly. The simulated data have no unique event IDs.

[The SQL view](../sql/01_customers.sql) aggregates 63,823 events by customer before joining to assignments. This prevents frequent users from receiving extra weight. It reconciles the transaction counts and produces 12,000 rows. The 4,645 customers with zero follow-up transactions count as inactive.

**Why use a simultaneous control?** Control retention rose from 56.67% in January to 61.30% in March. That 4.63 pp change is almost as large as the overall experiment lift. Comparing March customers with January customers would mix the offer effect with cohort differences. The [cohort query](../sql/02_cohorts.sql) calculates changes within each arm.

![Retention by signup cohort and experiment arm](../assets/chart_1.png)

## Estimate the offer effect

For each outcome, subtract the control rate from the offer rate. The [experiment totals](../results/04_experiment.csv) give 277 additional retained customers and 41 additional opt-outs across equal-sized arms. For example, the estimated retention lift is `(3,816 − 3,539) / 6,000 = 0.046167`, or 4.62 pp.

The two-sided z-test pools the two rates under the null hypothesis of equal proportions. Each 95% confidence interval uses separate arm variances. For rates `p₁` and `p₀` and sample sizes `n₁` and `n₀`, the standard error is `√[p₁(1−p₁)/n₁ + p₀(1−p₀)/n₀]`. The interval extends approximately 1.96 standard errors on each side of the estimate.

| Outcome | Estimated difference | 95% interval | Two-sided p-value |
|---|---:|---:|---:|
| Retention | +4.62 pp | +2.88 to +6.36 pp | 2.09 × 10⁻⁷ |
| Marketing opt-outs | +0.68 pp | +0.13 to +1.23 pp | 0.015 |

The baseline transaction count has a standardized mean difference of −0.016 between arms. With a 60% baseline, a 3 pp minimum detectable effect, 80% power and two-sided 5% significance, the original test against zero lift needs about 4,129 customers per arm. Demonstrating that lift exceeds the break-even point requires a different calculation.

## Decide whether to expand

The scenario assumes ₹300 contribution per additional retained customer and ₹9 cost per offer, including offers sent to people who would have stayed active anyway.

| Calculation | Result |
|---|---:|
| Break-even lift, ₹9 ÷ ₹300 | 3.00 pp |
| Estimated incremental contribution, 277 × ₹300 | ₹83,100 |
| Cost of sending 6,000 offers | ₹54,000 |
| Estimated net contribution across offers | ₹29,100 |
| Estimated net contribution per offer | ₹4.85 |

Apply `margin × lift − cost` to each end of the retention interval, using lift as a fraction. The resulting lower bound is −₹0.37 per offer. Expansion requires a lower bound **above ₹0** and an upper bound for additional opt-outs **below 1 pp**. Equality fails either strict condition.

The [nine scenarios](../results/economics.csv) vary cost and margin while holding response rates fixed. None passes both requirements. At ₹300 margin, lowering cost below roughly ₹8.63 would resolve the financial concern alone. The model excludes long-term costs from losing marketing consent.

## Activity segments

The [segment query](../sql/03_segments.sql) uses activity observed before assignment. The 3,477 customers with one or two transactions show 6.97 pp lift. The remaining 8,523 show 3.70 pp lift. The analysis subtracts the two unrounded lifts and combines their standard errors in quadrature because the groups are disjoint.

The estimated 3.28 pp gap has a 95% interval of −0.58 to +7.13 pp and a two-sided p-value of 0.096. Both segments have the same simulated treatment effect. Treat this sample difference as an exploratory finding.

## Inactivity model

The model estimates the probability of zero transactions in days 31–60 without an offer. It fits logistic regression to 1,994 January controls and evaluates 2,031 March controls. February separates the cohorts. The model standardizes transaction count, distinct active days and recency using January means and standard deviations. The [leakage test](../tests/test_analysis.py) removes all later events and checks that the features remain identical.

| March control metric | Result | Interpretation |
|---|---:|---|
| ROC-AUC | 0.531 (0.503–0.558) | Weak ranking. The interval uses 400 customer bootstrap samples with the fitted model held fixed. |
| Average precision | 0.407 | The fraction inactive is 0.387. |
| Brier score | 0.23939 | Lower is better. Predicting the January inactivity rate for everyone gives 0.23937. |
| Highest risk group | 49.84% predicted, 39.51% observed | The model overpredicts inactivity by about 10.33 pp in this group. |

![March calibration and mean absolute linear SHAP contributions](../assets/chart_4.png)

For each feature, the exact linear interventional SHAP contribution on the log-odds scale is `(value − January mean) × coefficient in original units`. Adding those contributions to the base log-odds and applying the logistic function reconstructs the [saved risk score](../results/march_scores.csv). Correlated inputs complicate interpretation. These contributions explain the fitted model and cannot establish which features cause inactivity.

A high predicted risk does not establish that an offer will help. Evaluating targeting requires evidence of a difference in treatment effects. Relative days and signup months also limit how closely the split can represent live scoring dates.

## Follow-up experiment

Test a less intrusive message against a fresh control. Randomize within early activity segments and keep the financial and opt-out thresholds fixed.

The [notebook](../Bank_Retention_Analysis.ipynb) uses a normal approximation with fixed alternative variances and 90% power for each criterion. Under those assumptions, the union bound gives at least 80% joint power if each marginal target holds.

| Planning assumption | Distance from decision threshold | Customers per arm |
|---|---:|---:|
| Retention rises from 60% to 65% | 5 pp lift − 3 pp break-even | 12,281 |
| Opt-outs rise from 2% to 2.3% | 1 pp limit − 0.3 pp increase | 9,022 |

Use the larger estimate, **12,281 per arm before attrition**, as a starting point. Simulate the design before use and size any confirmatory subgroup test separately. A 30-day gap in activity does not establish permanent account closure. No real bank or campaign performance can be inferred from this exercise.

## Reproduction notes

The [local workflow](../README.md#run-the-project) uses seed 41 for data generation and 123 for the bootstrap. The reference rerun used Python 3.12, NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0, scikit-learn 1.8.0 and Matplotlib 3.10.8.

Very small numerical differences can affect the ordering of nearly tied predictions. The published ROC-AUC was 0.5312834 and the reference rerun gave 0.5312803. Both round to 0.531. Compare metrics at reporting precision. The dashboard checks use the inline JavaScript and a simulated document. The optional PostgreSQL and Streamlit paths are separate from the tested SQLite workflow.
