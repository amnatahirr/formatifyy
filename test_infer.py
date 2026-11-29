import sys
sys.path.insert(0, 'brain/ml/para_rel')
from para_relevance_local import LocalParaRelevance as L
m = L()
db = ("The database stores all user accounts, orders and product records in relational tables. "
      "Each table has a primary key, and foreign keys link orders to customers so that data stays consistent "
      "and queries run quickly even when the number of records grows.")
tests = [
    ("right heading", db, "3.2 Database Design", "System Design"),
    ("wrong heading", db, "4.1 Unit Testing", "System Testing"),
    ("no chapter",    db, "3.2 Database Design", ""),
]
for name, para, head, chap in tests:
    print(name, '->', m.score(para, head, chap))
