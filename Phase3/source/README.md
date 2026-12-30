# PayCore NG • Phase 2
Oluwadolapo Oginni | AI-assisted HR systems portfolio

Open PayCoreNG_Review.html in a browser for the December case study. All data is fictional. For a hands-on exercise, set aside the review and data/exceptions.csv until you have compared data/staging.csv with the December rows of data/payroll.csv. Find the excess, determine which errors do not change net pay, and decide whether Finance can release the file.

## Run locally
Extract the complete directory. No packages or server needed. With Python 3.10+ run these commands in the extracted directory (on Windows, py can replace python).

    python verify.py
    python explore.py

To regenerate all synthetic records run the following in order. Rebuilding replaces the generated demo database and CSV files, so work on a copy.

    python build.py
    python verify.py
    python report.py

The report is a fixed December case study. If changing the scenario, review the narrative and acceptance assertions as well. The included Python scripts and analysis.sql use SQLite. Open data/paycore.sqlite in any SQLite viewer. For the planned PostgreSQL application, use an empty database and run the following from this directory with psql installed. This import is supplied for portability and has not been run against a live PostgreSQL instance.

    psql -X -v ON_ERROR_STOP=1 -d paycore_demo -f postgres.sql

## Reading the records
Each data CSV corresponds to the table or view named in schema.sql. Dates use ISO format. Preserve local staff IDs as text, including leading zeros. Empty CSV fields indicate null. Amounts are integer kobo, except the NGN examples in PayCoreNG_UAT.csv. Divide by 100 for naira. Rates in rules are basis points, so 800 means 8%. Boolean flags use 1 for yes. Read the monthly and exceptions views for derived values.

- companies → employees → contracts. The 500 employees are distinct over the pilot. Local IDs repeat across companies. Use emp globally or company plus staff_id. Status is as of 31 December 2026.
- terms holds effective inclusive pay intervals. Executive extra is 20% of recurring pay, standard extra is 10%. Salary revisions are 12%. Contracts do not imply actual employee agreements.
- components defines flags. events contains approved amounts as units × rate. Unpaid days reduce inclusive calendar days rather than paying a negative event. No extra proration on one-off earnings.
- loans → recoveries records original principal, first due month, scheduled recovery and remaining balance. No interest. A leaver's balance is retained for review.
- elections and rules describe simulated settings. openings assumes no income or withholding from previous employers. Parameters are embedded in build.py for repeatability. Editing rules alone does not change results.
- runs → payroll is one locked synthetic version per company and month with one line per paid person. annual_projection is monthly gross × 12. decisions and exports store simulated review history and control totals. Snapshot IDs are references, not archived source files. journal records debits and credits. No real banking details or payment instructions are included.
- staging is an isolated December test extract. exceptions compares known keys with approved rows and treats later copies as duplicates. It only covers the four seeded defect classes. No actual payment has been made.

## Limits and source basis
This is a historical simulation for development. Each month is annualised independently, including one-off payments. No cumulative true-up, minimum-tax handling, rent relief, special exemptions, or prior employment income. Employee and employer pension use 8% and 10% of recurring pay. Elected NHF uses 2.5% of gross. Simulated NSITF and ITF charges each use 1% of gross, with ITF treated as an accrual. Each non-zone employer is assumed eligible. These are fixture assumptions from Phase 1. The underlying income definitions, eligibility, evidence, tax treatment and adjustments must be reviewed before any live payroll.

The Phase 1 acceptance register remains a backlog. verification.txt records dataset checks only. Import rejection, workflow permissions, actual payslips, payroll rules, disbursement and filing are outside this build.

References for the illustrative 2025 and 2026 calculations:
- https://lirs.gov.ng/assets/docs/newcalculation.pdf
- https://lirs.gov.ng/assets/docs/PITA-Ammendment.pdf
- https://www.nass.gov.ng/documents/download/11249
- https://www.jtb.gov.ng/assets/2026-pit-guidelines-TJG3n9-T.pdf
- https://pencom.gov.ng/wp-content/uploads/2018/01/PRA_2014.pdf
- https://login.nipc.gov.ng/assets/resources/business-facilitation-miscellaneous-provisions-act-2022/business-facilitation-misc-provisions-act-2022.pdf
- https://www.nsitf.gov.ng/services
- https://www.itf.gov.ng/employer_reg/
