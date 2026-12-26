"""Eski ve güncel istatistikleri yalnız geçici SQLite üzerinde karşılaştır."""
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import date
from statistics import median
from time import perf_counter
import bgui6_server as s

OLD = """SELECT d.day, d.seconds, count(p.page) AS pages
        FROM reading_daily d LEFT JOIN reading_page_days p
        ON p.profile_id=d.profile_id AND p.day=d.day
        WHERE d.profile_id=? AND d.day BETWEEN ? AND ?
        GROUP BY d.day,d.seconds ORDER BY d.day"""
args=(1,'2026-04-01','2026-04-30')


def measure(db,sql):
    samples=[]
    for _ in range(11):
        start=perf_counter()
        rows=[tuple(r) for r in db.execute(sql,args)]
        samples.append((perf_counter()-start)*1000)
    return rows,round(median(samples),3)


with TemporaryDirectory() as tmp:
    s.DB_PATH=Path(tmp)/'demo.db'
    s.BOOKS_DIR=Path(tmp)
    s.init_db()
    with s.get_db() as db:
        db.execute("INSERT INTO profiles(name) VALUES ('Ada'),('Ece')")
        db.execute("INSERT INTO books(title,filename) VALUES('Demo','a.pdf')")
        days=['2026-04-%02d'%i for i in range(1,31)]
        db.executemany("INSERT INTO reading_daily VALUES(1,?,100,1)",[(d,) for d in days])
        db.execute("INSERT INTO reading_page_days VALUES(2,?,1,1)",(days[0],))
        for low,high in [(0,0),(0,10),(10,1000)]:
            db.executemany('INSERT INTO reading_page_days VALUES(1,?,1,?)',
                ((day,p+1) for day in days for p in range(low,high)))
            old,a=measure(db,OLD)
            new,b=measure(db,s.DAILY_STATS_SQL)
            assert old==new
            assert s.statistics_data(db,1,date(2026,4,30))['month']==dict(seconds=3000,pages=30*high)
            print(30*high,'kayıt, eski',a,'ms, yeni',b,'ms')
        plan=[r[3] for r in db.execute('EXPLAIN QUERY PLAN '+s.DAILY_STATS_SQL,args)]
        assert not any('TEMP B-TREE' in line for line in plan),plan
