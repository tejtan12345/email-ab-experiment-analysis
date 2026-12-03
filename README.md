# Email Campaign Experiment: A/B/n Testing and Causal Analysis

Does sending a promotional email change conversion or revenue? Analyze a randomized 64,000-customer experiment in which one group received no email, one received a men's-merchandise email, and one received a women's-merchandise email. Follow-up spans two weeks.

## Executive results

![Conversion and visit rates](reports/group_rates.svg)

| Outcome | No email | Men's email | Women's email |
|---|---:|---:|---:|
| Customers | 21,306 | 21,307 | 21,387 |
| Conversion rate | 0.573% | **1.253%** | 0.884% |
| Visit rate | 10.617% | **18.276%** | 15.140% |
| Spend per assigned customer | 0.653 | **1.423** | 1.077 |

The men's email increased conversion by **0.681 percentage points (118.8% relative)** versus control, with a 95% interval of [0.500, 0.861] percentage points and Holm-adjusted p = 6.09e-13. The women's email increased conversion by **0.311 points (54.3% relative)**, with a 95% interval of [0.150, 0.472] points and adjusted p = 0.000314.

![Conversion effect sizes](reports/conversion_effects.svg)

Both campaigns also increased visits and average spend per assigned customer. Men's email added 0.770 spend units per customer (95% CI 0.485–1.055); women's email added 0.424 (0.169–0.680). All six treatment versus control comparisons were significant at a Holm-adjusted 5% level. The direct treatment contrast favored men's email for conversion by 0.369 percentage points (exploratory Holm-adjusted p = 0.000410). Costs are absent, so these are incremental spend effects, and profitability cannot be established from this dataset.

## EDA and experiment checks

- Allocation check against equal thirds: chi-square p = 0.904.
- No missing values in the provided records. Identical rows are retained because customer IDs are absent and different people can share observed attributes.
- Both treatment arms had absolute standardized differences below 0.008 for pre-period spend and recency.
- The approximate 80% power minimum detectable conversion difference is 0.254 percentage points at a Bonferroni-adjusted threshold across six tests.
- Exploratory channel comparisons are corrected separately; the women's email effect in the phone subgroup is inconclusive. A difference in subgroup significance does not establish a treatment interaction.

![Spend distributions](reports/spend_distributions.svg)

<details>
<summary>Statistical hypotheses and inference</summary>

The primary outcome is conversion in the full assigned group. For each treatment, H0 states that the outcome mean equals the no-email group mean. H1 states that the means differ. Use two-sided pooled proportion z-tests for visits and conversion, with unpooled normal intervals for effects, and a Welch t-test for spend including zeros. Adjust the family of six p-values using Holm's method. Report unadjusted 95% effect intervals, absolute differences, relative lift, and a separate exploratory treatment contrast. The power calculation is retrospective planning using the control rate and equal-sized arms. Conclusions apply to this original population and timeframe.

</details>

## Reproduce

Download Kevin Hillstrom's [original MineThatData challenge](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html?m=0). The original host had a TLS certificate error during this run; the CSV was obtained from its [public mirror](https://github.com/W-Tran/uplift-modelling/blob/master/data/hillstrom/Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv). Data is linked rather than redistributed because the original challenge does not specify a formal open-data license.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -v
python analysis.py hillstrom.csv --output reports
```

[Detailed results and corrected p-values](reports/results.json).
