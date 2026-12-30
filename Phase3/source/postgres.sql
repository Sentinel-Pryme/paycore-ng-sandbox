BEGIN;
CREATE TABLE companies(company TEXT PRIMARY KEY, name TEXT UNIQUE NOT NULL, expected INTEGER NOT NULL);
CREATE TABLE employees(emp TEXT PRIMARY KEY,company TEXT NOT NULL REFERENCES companies,staff_id TEXT NOT NULL,full_name TEXT NOT NULL,residence TEXT NOT NULL,department TEXT NOT NULL,grade INTEGER NOT NULL,bank_token TEXT UNIQUE NOT NULL,status TEXT NOT NULL,UNIQUE(company,staff_id),UNIQUE(company,emp));
CREATE TABLE contracts(emp TEXT PRIMARY KEY REFERENCES employees,kind TEXT NOT NULL,hired DATE NOT NULL,last_paid DATE,CHECK(last_paid>=hired));
CREATE TABLE terms(emp TEXT REFERENCES employees,starts DATE,ends DATE,structure TEXT NOT NULL,basic BIGINT NOT NULL CHECK(basic>0),housing BIGINT NOT NULL,transport BIGINT NOT NULL,extra BIGINT NOT NULL,approval TEXT UNIQUE NOT NULL,PRIMARY KEY(emp,starts),CHECK(ends>=starts));
CREATE TABLE components(code TEXT PRIMARY KEY,taxable INTEGER NOT NULL,pensionable INTEGER NOT NULL);
CREATE TABLE events(event_id TEXT PRIMARY KEY,emp TEXT NOT NULL REFERENCES employees,period DATE NOT NULL,code TEXT NOT NULL REFERENCES components,units INTEGER NOT NULL CHECK(units>0),rate BIGINT NOT NULL CHECK(rate>=0),approval TEXT UNIQUE NOT NULL);
CREATE TABLE loans(loan_id TEXT PRIMARY KEY,emp TEXT NOT NULL REFERENCES employees,kind TEXT NOT NULL,first_due DATE NOT NULL,principal BIGINT NOT NULL CHECK(principal>0),instalment BIGINT NOT NULL CHECK(instalment>0));
CREATE TABLE rules(rule_id TEXT PRIMARY KEY,jurisdiction TEXT NOT NULL,starts DATE NOT NULL,ends DATE NOT NULL,rate_bp INTEGER,basis TEXT NOT NULL,review_status TEXT NOT NULL);
CREATE TABLE elections(emp TEXT REFERENCES employees,scheme TEXT,starts DATE,ends DATE,eligible INTEGER NOT NULL,evidence TEXT NOT NULL,reviewer TEXT NOT NULL,PRIMARY KEY(emp,scheme,starts));
CREATE TABLE openings(emp TEXT REFERENCES employees,tax_year INTEGER,prior_gross BIGINT NOT NULL,prior_paye BIGINT NOT NULL,PRIMARY KEY(emp,tax_year));
CREATE TABLE runs(run TEXT PRIMARY KEY,company TEXT NOT NULL REFERENCES companies,period DATE NOT NULL,kind TEXT NOT NULL,version INTEGER NOT NULL,snapshot TEXT UNIQUE NOT NULL,status TEXT NOT NULL,correction_of TEXT REFERENCES runs,UNIQUE(company,period,kind,version),UNIQUE(run,company));
CREATE TABLE payroll(run TEXT,company TEXT NOT NULL,emp TEXT,paid_days INTEGER NOT NULL,recurring BIGINT NOT NULL,variable_pay BIGINT NOT NULL,gross BIGINT NOT NULL,pension BIGINT NOT NULL,nhf BIGINT NOT NULL,annual_projection BIGINT NOT NULL,paye BIGINT NOT NULL,recovery BIGINT NOT NULL,net BIGINT NOT NULL,employer_pension BIGINT NOT NULL,nsitf BIGINT NOT NULL,itf_accrual BIGINT NOT NULL,PRIMARY KEY(run,emp),FOREIGN KEY(run,company) REFERENCES runs(run,company),FOREIGN KEY(company,emp) REFERENCES employees(company,emp),CHECK(net=gross-pension-nhf-paye-recovery AND net>=0 AND gross=recurring+variable_pay));
CREATE TABLE recoveries(loan_id TEXT REFERENCES loans,run TEXT REFERENCES runs,emp TEXT NOT NULL,amount BIGINT NOT NULL CHECK(amount>0),balance BIGINT NOT NULL CHECK(balance>=0),PRIMARY KEY(loan_id,run),FOREIGN KEY(run,emp) REFERENCES payroll(run,emp));
CREATE TABLE decisions(run TEXT REFERENCES runs,step INTEGER,actor TEXT NOT NULL,action TEXT NOT NULL,recorded_at TEXT NOT NULL,reason TEXT NOT NULL,PRIMARY KEY(run,step));
CREATE TABLE exports(export_id TEXT PRIMARY KEY,run TEXT UNIQUE NOT NULL REFERENCES runs,total_net BIGINT NOT NULL,reconciled INTEGER NOT NULL);
CREATE TABLE journal(run TEXT REFERENCES runs,account TEXT,debit BIGINT NOT NULL,credit BIGINT NOT NULL,PRIMARY KEY(run,account));
CREATE TABLE staging(source_row INTEGER PRIMARY KEY,run TEXT NOT NULL,emp TEXT NOT NULL,gross BIGINT NOT NULL,net BIGINT NOT NULL,bank_token TEXT);
CREATE VIEW monthly AS SELECT r.period,r.company,count(*) AS paid_staff,sum(p.gross) AS gross,sum(p.net) AS net,sum(p.gross+p.employer_pension+p.nsitf+p.itf_accrual) AS cost FROM payroll p JOIN runs r ON p.run=r.run GROUP BY r.period,r.company;
CREATE VIEW exceptions AS
WITH ranked AS (SELECT s.*,row_number() OVER(PARTITION BY run,emp ORDER BY source_row) AS seq FROM staging s)
SELECT s.source_row,s.run,s.emp,CASE WHEN s.seq>1 THEN 'Duplicate' WHEN s.bank_token IS NULL THEN 'Missing token' WHEN s.gross<>p.gross THEN 'Gross mismatch' ELSE 'Net mismatch' END AS issue,s.net-CASE WHEN s.seq>1 THEN 0 ELSE p.net END AS net_delta
FROM ranked s JOIN payroll p ON s.run=p.run AND s.emp=p.emp
WHERE s.seq>1 OR s.bank_token IS NULL OR s.gross<>p.gross OR s.net<>p.net;

\copy companies FROM 'data/companies.csv' WITH (FORMAT csv, HEADER true)
\copy employees FROM 'data/employees.csv' WITH (FORMAT csv, HEADER true)
\copy contracts FROM 'data/contracts.csv' WITH (FORMAT csv, HEADER true)
\copy terms FROM 'data/terms.csv' WITH (FORMAT csv, HEADER true)
\copy components FROM 'data/components.csv' WITH (FORMAT csv, HEADER true)
\copy events FROM 'data/events.csv' WITH (FORMAT csv, HEADER true)
\copy loans FROM 'data/loans.csv' WITH (FORMAT csv, HEADER true)
\copy rules FROM 'data/rules.csv' WITH (FORMAT csv, HEADER true)
\copy elections FROM 'data/elections.csv' WITH (FORMAT csv, HEADER true)
\copy openings FROM 'data/openings.csv' WITH (FORMAT csv, HEADER true)
\copy runs FROM 'data/runs.csv' WITH (FORMAT csv, HEADER true)
\copy payroll FROM 'data/payroll.csv' WITH (FORMAT csv, HEADER true)
\copy recoveries FROM 'data/recoveries.csv' WITH (FORMAT csv, HEADER true)
\copy decisions FROM 'data/decisions.csv' WITH (FORMAT csv, HEADER true)
\copy exports FROM 'data/exports.csv' WITH (FORMAT csv, HEADER true)
\copy journal FROM 'data/journal.csv' WITH (FORMAT csv, HEADER true)
\copy staging FROM 'data/staging.csv' WITH (FORMAT csv, HEADER true)
COMMIT;
