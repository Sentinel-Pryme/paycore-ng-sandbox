# PayCore NG • Phase 5D
Oluwadolapo Oginni | AI-assisted HR technology portfolio

PayCore NG demonstrates how HR, Payroll, Finance, Internal Audit and employees handle different parts of a monthly pay cycle. The local app contains 500 synthetic profiles across five fictional employers, 24 months of payroll history and 120 company runs. Start with START_HERE.txt. Use the generated accounts file only on the local machine.

## Quick demonstration

Run Try_Roles.cmd on Windows or python try_roles.py after installing the requirements. This launches an isolated, temporary December 2026 simulation. Each run generates new credentials. Sign out between roles in the same tab. Simultaneous reviewers of one running server need distinct browser profiles.

| Username | First page | What to try |
|---|---|---|
| hrlead | People decisions | Approve the promotion, examine the document check and see the transfer still with Payroll. |
| checker | Payment verification | Open Inspect payment lines, compare the Apex Holdings file with the approved schedule and enter a reason to confirm it. |
| signer | Payment authorisation | Review the ApexHR total and reviewer note. After Checker confirms Apex Holdings, refresh and sign that schedule too. Check the Sign-off register. |
| finance | Finance overview | Open Approve payroll to see the status of each company. A returned file needs a new comparison. |

Start_PayCore.cmd starts the saved simulation. Use U on first launch to copy a previous 5B, 5C or 5C.1 folder. Existing matched files from 5C that lack original draft lines require a new Finance upload before Checker can confirm. Earlier reviewer notes are recovered from the event log by run, version and file reference where available. Fully signed and locked runs retain their status.

## Five functions, nine accounts
| Workspace | Accounts | Responsibility |
|---|---|---|
| HR | hr, hrlead | HR imports updates, initiates basic pay changes, reviews movements and routes employee cases. The HR manager decides assigned personnel cases. |
| Payroll | payroll | Validate pay, inspect earnings, loans and exceptions, issue statement previews, propose corrections and lock authorised runs. Basic pay editing is reserved for HR. |
| Finance | finance, checker, signer | Approve payroll, track cost budgets, reconcile bank drafts and record remittance references. Two independent accounts review payment lines and sign the reviewed schedule. |
| Audit | audit | Inspect ApexPay controls, export event evidence and raise findings. Payroll data is read-only. |
| Employee | ah001, ap001 | View personal statements, gross and net earnings, year-to-date deductions and pension contributions. Submit pay queries or advances. |

The company selector is a view filter within the server-granted scope. Employee and specialist accounts cannot fetch the staff register. Finance and Audit see IDs and departments instead of staff names. PDF statements are limited to payroll and the individual concerned. Employee statements use the latest locked data, or the historic simulation if no version has been locked. Role-specific exports use the selected scope. Audit logs can contain reviewer notes, so keep names and sensitive details out of free text.

## Walkthrough • December 2026
Use a fresh demo and Apex Holdings for the supplied v1 samples. A migrated database may already have revisions or completed steps. Change companies or use a clean copy in that case.

1. As payroll, open Process payroll, choose Apex Holdings and validate the register.
2. As hr, open Payroll review. Check the variances, enter a review explanation and confirm the ITF pilot assessment. HR can return the run to draft. The pilot assumes non-zone companies. This is not a regulatory determination.
3. As finance, approve the run. In the same company, upload samples/AH_Dec_v1_Short.csv. The one-kobo mismatch holds the lock. Compare samples/AH_Dec_v1_Match.csv and note the reference. In Funding, enter a monthly cost budget to compare it with employer cost.
4. As checker, inspect the matched payment lines and confirm or decline with a reason. As signer, check the reviewed summary and sign. Successfully replacing the bank file invalidates both approvals. A rejected replacement keeps the previous approvals. For an upgraded, previously matched but unlocked 5B run, re-upload the control file in Finance to start the new review.
5. As payroll, lock the signed run. As finance, record a simulated remittance reference under Funding. No bank or regulator receives a message.
6. As hr, create a linked monthly correction for AH001. Increase monthly basic to NGN 250,000. Earlier versions remain accessible. Repeat the approvals with a new bank file for the positive difference only. Negative corrections require separate review. Do not reuse v1 files.
7. As audit, review the December ApexPay register. For an exception exercise use Apex Digital as payroll, where the original 20 test exceptions are located. ApexPay-only audit cannot see Apex Digital.

## Request workflows
| Request | Sequence |
|---|---|
| Onboarding, promotion, transfer or exit | HR → Payroll → HR manager |
| Document check | HR → HR manager |
| Basic salary revision | HR proposes a new payroll version → Payroll validates → HR reviews → Finance approves |
| Payroll correction request | Payroll → HR → Finance |
| Advance | Employee → HR → Finance |
| Pay query | Employee → Payroll |
| Audit finding | Auditor → Payroll → HR |
| Matched bank payment | Finance → Payment reviewer → Signatory → Payroll locks |

The inbox and badges update when the page reloads. Request approvals record decisions, reasons and handoffs. They do not automatically add a new hire, change employment terms, post an advance, transfer funds or attach real documents. Use the separate versioned payroll action to apply an authorised basic pay revision for that month. The model does not recalculate later periods. The importer updates existing synthetic profiles, using the company and local staff ID. A budget must be present to save a remittance reference. Amounts in bank sample files are integer kobo.

## Handling conflicts and rejected files

A changed run or funding record makes an earlier form out of date. Refresh and review the new values before trying again. A duplicate submission of the same request form is recorded once. Reopening a blank form creates a separate request. A new HR preview is required if the affected staff profiles have changed. An invalid replacement leaves a previously matched, checked or signed file intact. A valid replacement needs fresh independent approval.

The simulation supports positive differences after a lock. A reduction needs a separate recovery process outside this demo. This release prevents a new reduction from replacing a locked version. It does not repair historical data automatically.

## Test evidence
Run the following in a fresh virtual environment. Node 20+ is used for the last UI checks. The optional PyMuPDF package enables extraction of the employee statement text in the server suite.

- python test_phase5d.py exercises conflicting saves and repeated actions against a disposable pilot. The original baseline failures are labelled in evidence/Baseline_5C_1.txt.
- python test_live.py launches a temporary local server and saves test downloads to temporary storage. Install PyMuPDF for PDF text and layout checks.
- python test_specialists.py checks queues, data separation, reviewer handoff, returns and session changes.
- python test_upgrade5c.py verifies an upgrade with older payment records.
- python test_upgrade.py verifies a copied prior database, login preservation, a locked snapshot and the overwrite guard.
- python test5b.py runs inherited server checks with the new approval chain and the additional roles_test.py scenarios.
- python acceptance.py and python Phase3/check.py exercise the payroll fixtures and calculation engine.
- python test_exports.py uses Node to generate 360 temporary CSV files, then checks their fields and financial totals in Python.
- node ui.cjs checks approved-only totals, variance thresholds and comparison isolation.
- evidence/ contains the captured output. The browser checks used local Qt WebEngine sessions. The JavaScript fixtures require a test harness to supply temporary credentials, repeat the checks after navigation and select the appropriate sample data. No passwords are packaged. See Browser.txt for the tested scenarios.
- legacy/ holds prior QA materials. Its original run instructions and tests describe 5B, before the additional approvals.

## Release limits
This pilot is for a trusted local workstation. The owner of the local folder can use any demo account. Real deployment requires identity provisioning, separate credential delivery, a privacy and security review, validated statutory inputs and user acceptance. No production connection, payment transmission, independent compliance certification or external notifications are included. Linux server and browser tests were performed. Windows launcher behaviour, physical printing, native browser download prompts and human sign-off still require verification.
