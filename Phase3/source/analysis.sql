-- 1. Monthly bridge. Amounts below are converted from kobo to NGN.
SELECT period,sum(paid_staff) paid,sum(gross)/100.0 gross_ngn,sum(net)/100.0 net_ngn,
sum(cost)/100.0 cost_ngn FROM monthly GROUP BY period ORDER BY period;
-- 2. Paid leavers. Inclusive last paid date.
SELECT p.company,p.emp,c.last_paid,p.paid_days,p.net/100.0 net_ngn
FROM payroll p JOIN contracts c USING(emp) JOIN runs r USING(run)
WHERE r.period='2026-12-01' AND c.last_paid IS NOT NULL;
-- 3. Independent control totals before reviewing the exceptions.
SELECT 'staged' source_name,count(*) rows_in_file,sum(net)/100.0 net_ngn FROM staging
UNION ALL SELECT 'approved',count(*),sum(net)/100.0 FROM payroll JOIN runs USING(run)
WHERE period='2026-12-01';
-- 4. Which errors change the payment total?
SELECT issue,count(*) affected,sum(net_delta)/100.0 excess_ngn
FROM exceptions GROUP BY issue ORDER BY issue;
-- 5. Identify any former staff with remaining debt for follow-up.
SELECT l.emp,l.loan_id,(l.principal-coalesce(sum(r.amount),0))/100.0 due_ngn
FROM loans l JOIN contracts c USING(emp) LEFT JOIN recoveries r USING(loan_id)
WHERE c.last_paid IS NOT NULL GROUP BY l.emp,l.loan_id,l.principal
HAVING l.principal>coalesce(sum(r.amount),0);
-- 6. Steering control. A nonempty result means the journal is out of balance.
SELECT run,sum(debit-credit) difference_kobo FROM journal GROUP BY run HAVING sum(debit-credit)<>0;
