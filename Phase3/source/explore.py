import sqlite3,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
db=sqlite3.connect('file:data/paycore.sqlite?mode=ro',uri=True)
for s in Path('analysis.sql').read_text().split(';'):
 if s.strip():
  print(s.strip().splitlines()[0])
  cur=db.execute(s)
  print(' | '.join(x[0] for x in cur.description))
  for r in cur:print(' | '.join(map(str,r)))
