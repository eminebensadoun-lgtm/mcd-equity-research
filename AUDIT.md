# Audit notes

Independent review of the group's Excel models and reports (Group Assignments 3 and 4).

## What was verified

| Check | Result |
|---|---|
| Python replica of the three-statement model vs Excel (revenue, EBIT, net income, EPS, cash, debt, equity, CFO, total assets, other assets, 2026-2030) | **max absolute difference 0.000** |
| Valuation vs Excel: DCF $222.97 / $231.94, P/E $250.59 / $261.61, exit multiple $287.28 / $301.02, blend $245.95 / $256.63, WACC 6.8133% | **match to the cent** (`python/tests`) |
| Historical income statement and cash flow 2021-2023 vs 10-K XBRL data (revenue, operating income, interest, tax, net income, CFO, capex, dividends, buybacks, debt issued and repaid, cash, equity) | match |
| Balance sheet balances 2026-2030 (balancing item, other assets) | OK; unexplained item USD 34-45m a year |
| Excel What-If Data Tables (WACC x g, WACC x margin) centre cell equals the base case | OK |
| Terminal value: FCFF2031 = NOPAT2031 x (1 - g/RONIC) = USD 10,235m | OK |

## Findings (none changes the conclusion)

1. **Debt series in the history tab.** The 2021-2025 long-term debt line comes from a data provider and is stated before fair-value adjustments: 2022 35,995 vs 10-K carrying amount 35,903.5; 2023 39,407 vs 39,345.3; 2024 38,464 vs 38,424; 2025 39,989 vs 39,973. The valuation uses the model's balance sheet (39,973), so it is unaffected. Recommendation: use carrying amounts and footnote the difference (`data/historical_2021_2025.csv` already does).
2. **Price date.** The valuation uses the 6 November 2026 close ($276.52). The 18 November close was about $274, which would move the blended gap from -7.2% to about -6.3% (still Hold).
3. **Fixed centre of the Data Table axes.** The centre WACC (6.8133%) is typed in; if inputs change, the axis does not follow. Link it to the WACC cell (and keep the table input cells on the same sheet).
4. **2026E is conservative.** Nine-month 2026 diluted EPS was $9.61; the model's full-year GAAP EPS is $12.46 versus a run-rate of roughly $12.7-12.8 and consensus of $12.94 (adjusted). Flagged in the report.
5. **FCFF conventions.** Stock-based compensation is not added back and acquisitions (other investing, $450m a year) are deducted. Both are conservative and disclosed.
6. **Beta dominates.** Tornado and Monte Carlo analyses (this repository) show that the beta/WACC choice moves the DCF target by more than every operating assumption combined.
7. **Peer set.** Three franchisors (YUM, QSR, DPZ); the mean and median differ materially for the forward P/E (19.9x vs 17.6x). Chipotle is excluded deliberately (company-operated).

## Not verified

* 2024-2025 line items were taken from the group's model (rounded to USD 1m); the FY2025 10-K itself was not re-opened.
* Peer multiples and the consensus target are public web figures from November 2026 and change daily.
