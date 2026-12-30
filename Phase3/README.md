# PayCore NG • Phase 3
Oluwadolapo Oginni | AI-assisted payroll engineering case study | Synthetic data only

## Start with the evidence
Open results/monthly_NGN.csv and results/december_NGN.csv for amounts in naira. Extract results/payslips-2026-12.zip for individual draft PDFs. All other financial CSV amounts are integer kobo. Data in source/ is the original Phase 2 simulation. Its historical statements and payment review refer to that version.

1. Look up AH001. Bisi's NGN 450,000 monthly gross, less pension of 36,000 and PAYE of 57,020, yields NGN 356,980 net. Employer charges are separate.
2. Reconcile December 2026. The original file totals NGN 320,441,485.61. Its five duplicates add 2,277,636 and five incorrect net amounts add 25,000. Five missing tokens and five incorrect gross figures still need resolution. The original approved reference is 318,138,849.61. Use exceptions.csv to inspect all 20 issues.
3. Compare the recalculation independently. Original net less 595,799.94 in additional estimated December withholding gives 317,543,049.67. The amount change comes from PAYE alone. See bridge.csv. Never treat a simulation change as evidence that a payment error occurred.
4. Check review.csv. Six leavers show possible over-withholding totalling NGN 79,869.28. No automatic refund. AP138 also has an outstanding loan balance of NGN 78,000. Review separately without offsetting amounts.
5. Keep the payment file on hold. No live bank file or regulator filing is generated.

## Run from the extracted Phase3 directory
Python 3.10 or newer. On Windows use py instead of python if needed. The engine and tests use only the standard library. Re-running replaces the generated results. Keep a separate copy for experiments.

    python engine.py
    python check.py
    python engine.py --gross 450000
    python engine.py --target 500000
    python engine.py --gross 600000 --rent 2000000 --nhf

PDFs are prebuilt for December. For another month install ReportLab, then use:

    python -m pip install reportlab
    python payslips.py 2026-09

The tests expect the original configuration and a freshly generated register. results/tests.txt records the supplied run. The Phase 1 user acceptance backlog in source/ covers future application features too. Passing engine tests does not establish full product acceptance.

## Calculation design
The engine reads the supplied SQLite database in read-only mode and rebuilds 120 synthetic runs from original contracts, terms, elections, contribution rates, opening balances, approved events and scheduled loans. Legacy payroll rows serve only as comparison values. Intervals include both endpoints. Prorate regular earnings using calendar days after unpaid days, assign rounding residuals to basic pay, and add approved variable earnings once. Reject repeated event IDs, split or overlapping terms, unsupported zero paid days and negative net. Principal recovery never exceeds the outstanding balance. This replay assumes all historical runs are locked. It does not update the source.

The simulation projects actual taxable earnings to date plus current recurring earnings for future months, net of employee pension and elected NHF. It does not repeat current commissions or bonuses in future months. Forecast ordinary service through December unless processing the exit month. Subtract prior tax held and divide the balance over the remaining months including this one. December or exit closes the estimate. Round half up to kobo and route excess withholding to review. Opening balances in the supplied pilot are zero. The projection and spreading method are modelling decisions. Confirm the treatment of irregular earnings, transfers, refunds and final settlements with an appropriate payroll specialist before live use.

Standalone quotes compare annualised constant pay with full pensionable gross, 8% employee and 10% employer pension and optional 2.5% NHF. Amounts entered on the command line are whole naira. Rent is annual qualifying rent. Minimum input NGN 150,000 for ordinary salary scenarios. Gross-up finds the lowest whole-naira gross meeting the target. Quotes exclude loans and employer levies. The batch engine uses the Phase 2 rate table instead.

## Configuration
Edit policy.json in a working copy. The year arrays hold progressive band widths in naira and percentages. A null width is the remainder. Example settings for the batch run:

    "structures_pct": {"Standard": [55, 20, 15, 10]},
    "company_overrides_bp": {"AH": {"employer_pension": 1200}},
    "annual_rent_ngn": {"AH001": {"2026": 2000000}}

Components follow basic, housing, transport and extra. Total must remain 100. A rate of 1200 basis points equals 12%. Original terms apply where no structure is specified. These are scenario overrides for the full replay, not authorisations. Regenerate PDFs after changing the model.

## Scope and sources
The simulation covers ordinary salary income for five non-zone employers. It assumes covered staff, full recurring pay pensionable, elected NHF on gross, employer NSITF and monthly ITF accrual each at 1% of gross. The 2025 calculation uses consolidated relief and a simplified 1% minimum-tax floor on the adjusted base. The 2026 calculation uses eligible rent relief in place of that allowance. Minimum-wage exemptions, exceptional reliefs, cross-employer tax histories, statutory eligibility determinations, fund-specific base exceptions and mid-month salary changes require separate review. No production compliance claim.

Reference materials for the design:
- https://lirs.gov.ng/assets/docs/newcalculation.pdf
- https://lirs.gov.ng/assets/docs/PITA-Ammendment.pdf
- https://www.nass.gov.ng/documents/download/11249
- https://www.jtb.gov.ng/assets/2026-pit-guidelines-TJG3n9-T.pdf
- https://www.pencom.gov.ng/wp-content/uploads/2018/01/PRA_2014.pdf
- https://login.nipc.gov.ng/assets/resources/business-facilitation-miscellaneous-provisions-act-2022/business-facilitation-misc-provisions-act-2022.pdf
- https://www.nsitf.gov.ng/services
- https://www.itf.gov.ng/employer_reg/
