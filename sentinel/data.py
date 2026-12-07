"""Synthetic data and read-only analytics. No employer data."""
import csv, sqlite3, math, re
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'
REGIONS=('All','North','Central','South')
PERIODS=('latest','previous')
POLICIES=[
 ('POL-01','Reliability escalation','If on-time performance falls below 90 percent or drops by at least 3 percentage points, open a reliability review. Assign an operations owner and verify incident records before attributing causation.'),
 ('POL-02','Equipment investigation','For equipment failures and maintenance delays, review asset maintenance history, recurring fault codes and repair backlog. Verify whether affected assets overlap with delayed services.'),
 ('POL-03','Staffing and dispatch','For staffing shortages or dispatch delays, compare roster coverage and dispatch records against service schedules. Escalate persistent gaps to the duty manager.'),
 ('POL-04','External disruption review','For weather or external incidents, cross-check external disruption logs and timing. Separate controllable and uncontrollable factors before recommending changes.'),
 ('POL-05','Human approval and audit','All recommendations are drafts until an authorized reviewer approves them. Do not execute operational changes automatically. Record evidence identifiers, reviewer decision and uncertainty.'),
 ('POL-06','Data quality and privacy','Use aggregate operational metrics. Validate missing or duplicate records and denominator definitions. Never include sensitive employee or customer identifiers in an external model request.')]

def generate():
    DATA.mkdir(exist_ok=True)
    with (DATA/'service_metrics.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['date','period','region','scheduled','on_time'])
        from datetime import date,timedelta
        for i in range(14):
            for j,r in enumerate(REGIONS[1:]):
                p='previous' if i<7 else 'latest'; scheduled=1000
                base=[93,92,91][j] if i<7 else [83,86,89][j]
                fluct=[0,1,-1,0,2,-2,0][i%7]
                w.writerow([str(date(2026,11,23)+timedelta(days=i)),p,r,scheduled,(base+fluct)*10])
    with (DATA/'incidents.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['incident_id','period','region','category','delay_minutes'])
        k=0
        for p in ('previous','latest'):
            for j,r in enumerate(REGIONS[1:]):
                for cat,n,mins in [('Equipment',3+(6-j*2 if p=='latest' else 0),35),('Dispatch',3+(1 if p=='latest' else 0),24),('Staffing',2,20),('External',2,15)]:
                    for i in range(n):
                        k+=1; w.writerow([f'INC-{k:03d}',p,r,cat,mins+(i%3)*5])
    import json
    (DATA/'policies.json').write_text(json.dumps([dict(id=i,title=t,text=x) for i,t,x in POLICIES],indent=2)+'\n')

def db():
    c=sqlite3.connect(':memory:'); c.row_factory=sqlite3.Row
    c.executescript('CREATE TABLE metrics(date TEXT, period TEXT, region TEXT, scheduled INTEGER, on_time INTEGER); CREATE TABLE incidents(id TEXT, period TEXT, region TEXT, category TEXT, delay_minutes INTEGER);')
    for file,sql,keys in [('service_metrics.csv','INSERT INTO metrics VALUES(?,?,?,?,?)',('date','period','region','scheduled','on_time')),('incidents.csv','INSERT INTO incidents VALUES(?,?,?,?,?)',('incident_id','period','region','category','delay_minutes'))]:
        with (DATA/file).open(newline='') as f: c.executemany(sql,([r[k] for k in keys] for r in csv.DictReader(f)))
    c.execute('PRAGMA query_only=ON'); return c

def validate(region):
    if region not in REGIONS: raise ValueError('Invalid region')

def metrics(region):
    validate(region); c=db()
    try:
        where=' WHERE region=?' if region!='All' else ''; args=(region,) if where else ()
        rows=c.execute('SELECT period, SUM(scheduled) AS scheduled, SUM(on_time) AS on_time FROM metrics'+where+' GROUP BY period',args).fetchall()
        periods={r['period']:dict(r)|{'otp':round(100*r['on_time']/r['scheduled'],2)} for r in rows}
        daily=[dict(r) for r in c.execute('SELECT date, ROUND(100.0*SUM(on_time)/SUM(scheduled),2) AS otp FROM metrics'+where+' GROUP BY date ORDER BY date',args)]
        return {'source':'service_metrics.csv','region':region,'periods':periods,'delta_pp':round(periods['latest']['otp']-periods['previous']['otp'],2),'daily':daily,'target':90}
    finally: c.close()

def incidents(region):
    validate(region); c=db()
    try:
        where=' WHERE region=?' if region!='All' else ''; args=(region,) if where else ()
        rows=c.execute('SELECT category, period, COUNT(*) AS count, SUM(delay_minutes) AS minutes FROM incidents'+where+' GROUP BY category, period',args).fetchall()
        cats={}
        for r in rows: cats.setdefault(r['category'],{})[r['period']]={'count':r['count'],'minutes':r['minutes']}
        out=[]
        for cat,v in cats.items():
            a=v.get('latest',{'count':0,'minutes':0}); b=v.get('previous',{'count':0,'minutes':0}); out.append({'category':cat,'latest':a['count'],'previous':b['count'],'delta':a['count']-b['count'],'minutes':a['minutes']})
        return {'source':'incidents.csv','region':region,'categories':sorted(out,key=lambda r:(-r['delta'],-r['minutes']))}
    finally: c.close()

def search(query,top_k=3):
    if not isinstance(query,str) or not query.strip() or len(query)>400: raise ValueError('Query must contain 1–400 characters')
    if type(top_k)!=int or not 1<=top_k<=5: raise ValueError('top_k must be 1–5')
    import json
    docs=json.loads((DATA/'policies.json').read_text())
    tokenize=lambda s: re.findall(r'[a-z0-9]+',s.lower())
    terms=set(tokenize(query)); counts=[Counter(tokenize(d['title']+' '+d['text'])) for d in docs]; avg=sum(map(lambda x:sum(x.values()),counts))/len(counts)
    results=[]
    for d,tf in zip(docs,counts):
        score=0
        for t in terms:
            df=sum(t in x for x in counts); idf=math.log(1+(len(docs)-df+.5)/(df+.5)); freq=tf[t]
            score+=idf*freq*2.2/(freq+1.2*(.25+.75*sum(tf.values())/avg))
        if score>0: results.append(dict(d,score=round(score,4)))
    return {'source':'policies.json','method':'BM25 lexical retrieval','matches':sorted(results,key=lambda r:(-r['score'],r['id']))[:top_k]}
if __name__=='__main__': generate()
