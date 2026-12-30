import unittest,csv
from collections import Counter
from engine import *
class Pilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t=load()
        cls.rows,cls.ledger=simulate(cls.t)
        cls.old={(x['run'],x['emp']):x for x in cls.t['payroll']}
    def test_population(self):
        self.assertEqual(len(self.rows),11017)
        self.assertEqual(len({x['run'] for x in self.rows}),120)
        self.assertEqual({(r['run'],r['emp']) for r in self.rows},set(self.old))
    def test_terms_events(self):
        for r in self.rows:
            old=self.old[r['run'],r['emp']]
            for k in ['gross','recovery','pension','nhf','paid_days','employer_pension','nsitf','itf_accrual']:
                self.assertEqual(r[k],old[k])
    def test_salary(self):
        self.assertEqual(quote(45000000,2025)['net'],35584533)
        self.assertEqual(quote(45000000)['net'],35698000)
    def test_bands(self):
        for x,v in zip([800000,3000000,12000000,25000000,50000000,51000000],[0,330000,1950000,4680000,10430000,10680000]):
            self.assertEqual(tax(2026,x*100)[2],v*100)
    def test_relief(self):
        self.assertEqual(quote(45000000,2026,300000000)['annual_relief'],50000000)
        self.assertEqual(quote(45000000,2026,100000000)['annual_relief'],20000000)
    def test_solver(self):
        self.assertEqual(gross_up(50000000)['gross'],63958200)
        for y in [2025,2026]:
            for target in [15000000,50000000,125000000,550000000]:
                for nh in [True,False]:
                    s=gross_up(target,y,0,nh)
                    self.assertGreaterEqual(s['net'],target)
                    self.assertLess(quote(s['gross']-100,y,0,nh)['net'],target)
    def test_ledger(self):
        a={x['loan_id']:x['principal'] for x in self.t['loans']}
        for r in self.ledger:
            a[r['loan']]-=r['amount']
            self.assertEqual(a[r['loan']],r['balance'])
            self.assertGreaterEqual(r['balance'],0)
        self.assertEqual(a['LAP138'],7800000)
    def test_final_tax(self):
        paid=Counter();closed=0
        for r in self.rows:
            key=r['emp'],r['period'][:4]
            paid[key]+=r['paye']
            if r['final_period']:
                closed+=1
                self.assertEqual(paid[key]-r['refund_review'],r['annual_tax'])
        self.assertEqual(closed,len(paid))
    def test_balance(self):
        for r in self.rows:
            self.assertEqual(r['gross'],sum(r[k] for k in ['net','recovery','pension','nhf','paye']))
            self.assertEqual(r['cost'],r['gross']+r['employer_pension']+r['itf_accrual']+r['nsitf'])
    def test_journal(self):
        sums=Counter()
        with (OUT/'journal.csv').open() as f:
            for row in csv.DictReader(f):sums[row['run']]+=int(row['debit'])-int(row['credit'])
        self.assertEqual(len(sums),120)
        self.assertFalse(any(sums.values()))
    def test_legacy(self):
        dec={k:r for k,r in self.old.items() if k[0].endswith('2026-12')}
        flags=reconcile(self.t['staging'],dec,{r['emp']:r['bank_token'] for r in self.t['employees']})
        self.assertEqual(len(flags),20);self.assertEqual(sum(x['net_delta'] for x in flags),230263600)
    def test_repeat(self):
        t=dict(self.t);t['events']=t['events']+t['events'][:1]
        with self.assertRaises(ValueError):simulate(t)
    def test_overlap(self):
        t=dict(self.t);t['terms']=t['terms']+t['terms'][:1]
        with self.assertRaises(ValueError):simulate(t)
    def test_proration(self):
        self.assertEqual(next(r['gross'] for r in self.rows if r['emp']=='HR005' and r['period']=='2026-04-01'),15000000)
    def test_override(self):
        try:
            CFG['structures_pct']['Standard']=[60,20,10,10]
            CFG['company_overrides_bp']['AH']={'employer_pension':1200}
            a=next(r for r in simulate(self.t)[0] if r['emp']=='AH001')
            self.assertEqual(a['employer_pension'],5400000)
        finally:
            CFG['structures_pct'].clear();CFG['company_overrides_bp'].clear()
if __name__=='__main__':unittest.main(verbosity=2)
