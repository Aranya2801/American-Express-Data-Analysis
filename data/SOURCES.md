# Where the numbers come from

All American Express figures are copied by hand from the company's own earnings
tables (Exhibit 99.2 attached to each quarterly 8-K) and the FY2018 10-K. Dollar
amounts are in **millions of USD** unless the column name says otherwise
(`_b` = billions, `_m` = millions of cards).

I deliberately did **not** use aggregator sites (MacroTrends, Statista, etc.) for
the core dataset. An earlier version of this repo did, and a lot of it turned out
to be wrong — see "What was wrong with the old data" below.

## American Express (`axp_annual.csv`, `axp_quarterly.csv`, `axp_segments.csv`)

| Periods covered | Document | Link |
|---|---|---|
| Q4'24 – Q4'25, FY24–FY25, segments | Q4 2025 earnings tables | https://www.sec.gov/Archives/edgar/data/4962/000000496226000037/q425exhibit992.htm |
| Q4'23 – Q4'24, FY23–FY24, segments | Q4 2024 earnings tables | https://www.sec.gov/Archives/edgar/data/4962/000000496225000007/q424exhibit992.htm |
| Q4'22 – Q4'23, FY22–FY23, segments | Q4 2023 earnings tables | https://www.sec.gov/Archives/edgar/data/4962/000000496224000008/q423exhibit992.htm |
| Q4'21 – Q4'22, FY21–FY22, segments | Q4 2022 earnings tables | https://www.sec.gov/Archives/edgar/data/4962/000000496223000004/q422exhibit992.htm |
| Q4'20 – Q4'21, FY20–FY21 | Q4 2021 earnings tables | https://www.sec.gov/Archives/edgar/data/4962/000000496222000004/q421exhibit992.htm |
| Q4'19 – Q4'20, FY19–FY20 | Q4 2020 earnings tables | https://www.sec.gov/Archives/edgar/data/4962/000000496221000006/q420exhibit992.htm |
| Q4'18 – Q4'19, FY18–FY19 | Q4 2019 earnings tables | https://www.sec.gov/Archives/edgar/data/4962/000000496220000013/q419exhibit992.htm |
| Q4'17 – Q4'18, FY17–FY18 | Q4 2018 earnings tables | https://www.sec.gov/Archives/edgar/data/4962/000000496219000004/exhibit99_2.htm |
| Q1'17 – Q4'17 (recast) | Q1 2018 earnings tables | https://www.sec.gov/Archives/edgar/data/4962/000000496218000056/exhibit99_2.htm |
| FY2016 (recast) | FY2018 Form 10-K, Tables 1–5 | https://www.sec.gov/Archives/edgar/data/4962/000000496219000018/axp201810k.htm |
| 2026 Q1–Q3 (hold-out only) | Q2/Q3 2026 earnings releases | https://www.sec.gov/Archives/edgar/data/0000004962/000000496226000318/q226exhibit991.htm , https://www.sec.gov/Archives/edgar/data/0000004962/000000496226000405/q326exhibit991.htm |

Where two documents disagree I used the **most recent** one, because Amex restates
prior periods when it changes presentation.

## Things to know before using the data

1. **Revenue basis.** In 2018 Amex adopted the new revenue recognition standard
   using the full retrospective method back to 1 Jan 2016. Some card costs that used
   to be netted against discount revenue were moved into expenses, so recast
   revenue is ~$3B/year higher than what was originally reported for 2016–2017
   (e.g. FY2016: $35.4B recast vs $32.1B originally). Everything here is on the
   recast basis. Mixing the two bases creates a fake growth spike in 2018.
2. **Revenue line items get reshuffled.** "Processed revenue" was split out of
   discount revenue in 2022 and folded back into "service fees and other" in 2025.
   So I only store three lines that have stayed stable: `net_card_fees`,
   `non_interest_revenue` (total) and `net_interest_income`. "Spend & services"
   revenue in the analysis is `non_interest_revenue - net_card_fees`.
3. **Billed business definition changed in 2021.** Volume on cards issued by
   network partners moved out of billed business. FY2020 was recast (870.7B vs
   1,010.6B originally); 2016–2019 were not. The `billed_business_def` column flags
   this and the quarterly file only carries billed business from Q4'20 onward.
4. **ROE** is Amex's reported return on average equity, which is a trailing
   twelve-month figure even in the quarterly tables.
5. **Net write-off rates are not included.** The reported definition switched from
   "Card Member loans" to "loans and receivables combined" in 2023, so the series
   isn't comparable. I use provisions / revenue and provisions / loans instead.
6. FY2024 results include the gain on the Accertify sale (Q2 2024); Q3 2026 EPS
   includes the GBTG gain. Neither is adjusted out.

## Peers (`peers.csv`)

Rounded to the precision the companies report in their releases.

- Visa: FY2025 annual report — https://annualreport.visa.com/financials (fiscal year ends 30 Sep)
- Mastercard: Q4 2025 earnings release — https://s25.q4cdn.com/479285134/files/doc_financials/2025/q4/4Q25-Mastercard-Earnings-Release.pdf
- Capital One: Q4 2025 financial supplement — https://investor.capitalone.com/static-files/cb6c51ba-7c9a-422d-a2e3-3020fab70ee4
  (2025 includes Discover from the May 2025 close, so growth vs 2024 is mostly the acquisition)

## What was wrong with the old data

The first version of this project (May 2026) shipped CSVs that I can no longer
stand behind. A few examples, checked against the filings above:

| Field | Old CSV | Actual |
|---|---|---|
| FY2025 revenue | $80.46B | $72.23B (the old quarterly file even summed to $72.5B) |
| FY2025 net card fees | $8.45B | $9.99B ($8.45B is the 2024 number) |
| FY2025 net interest income | $9.10B | $17.36B |
| FY2018 revenue / EPS | $36.90B / $7.33 | $40.34B / $7.91 ($36.9B is recast 2017; $7.33 is *adjusted* EPS) |
| FY2024 billed business | $1.75T | $1.55T |
| Q1 2022 revenue | $12.49B | $11.74B |

The old customer-metrics file (spending category mix, female cardholder share,
tenure) and the NPS / "premium focus score" columns in the competitor file had no
traceable source, so they are gone rather than "fixed".
