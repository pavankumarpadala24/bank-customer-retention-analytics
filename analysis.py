"""Reproducible synthetic retention study. Run with python analysis.py."""
from pathlib import Path
import json
import math
import sqlite3

import numpy as np
import pandas as pd
from scipy.stats import norm
from scipy.special import expit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss

ROOT = Path(__file__).resolve().parent
Z = norm.ppf(.975)
FEATURES = ['first_tx', 'active_days', 'recency']


def simulate(seed=41):
    """Keep the random draw order of the original practice notebook."""
    rng = np.random.default_rng(seed)
    n = 12000
    ids = np.arange(1, n+1)
    month = rng.integers(0, 3, n)
    g = rng.permutation(np.repeat([0,1], n//2))
    early = 1 + rng.poisson(2.5,n)
    probability = .54 + .022*month + .08*(early >= 4) + .041*g
    keep = rng.random(n) < probability
    opt = (rng.random(n) < (.023 + .002*g)).astype(int)
    late = keep * (1 + rng.poisson(2,n))
    return {
        'customers':pd.DataFrame(dict(customer_id=ids, signup_month=np.array(
            ['2026-01','2026-02','2026-03'])[month])),
        'assignments':pd.DataFrame(dict(customer_id=ids, arm=np.where(g,'offer','control'),opt_out=opt)),
        'transactions':pd.DataFrame(dict(customer_id=np.r_[np.repeat(ids,early),np.repeat(ids,late)],
            day_num=np.r_[rng.integers(1,31,early.sum()),rng.integers(31,61,late.sum())]))}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(tables):
    c,a,t = (tables[x] for x in ['customers','assignments','transactions'])
    require(all(not d.isna().any().any() for d in tables.values()),'Missing source values')
    require(c.customer_id.is_unique and a.customer_id.is_unique,'Duplicate customer or assignment')
    require(len(c)==12000 and set(c.customer_id)==set(a.customer_id)==set(t.customer_id),'Unmatched IDs')
    require(set(c.signup_month)=={'2026-01','2026-02','2026-03'},'Invalid cohort')
    require(a.arm.value_counts().to_dict()=={'offer':6000,'control':6000},'Invalid allocation')
    require(a.opt_out.isin([0,1]).all() and t.day_num.between(1,60).all(),'Invalid flag or day')
    require(t[t.day_num<=30].customer_id.nunique()==len(c),'Missing pre-offer activity')
    # Two purchases on one day are allowed. Never deduplicate without event IDs.
    return {'customers':len(c),'assignments':len(a),'transactions':len(t),
            'same_day_extra_events':int(t.duplicated().sum()),'null_values':0,'unmatched_ids':0}


def query_tables(tables, sql):
    with sqlite3.connect(':memory:') as db:
        for key,frame in tables.items():
            frame.to_sql(key,db,index=False)
        db.executescript('''CREATE UNIQUE INDEX ck ON customers(customer_id);
          CREATE UNIQUE INDEX ak ON assignments(customer_id);
          CREATE INDEX tk ON transactions(customer_id,day_num);''')
        db.executescript(sql['01_customers'])
        read = lambda q: pd.read_sql_query(q,db)
        d = read('SELECT * FROM customer_metrics ORDER BY customer_id')
        require(len(d)==d.customer_id.nunique()==12000,'Join changed population')
        require(int((d.first_tx+d.next_tx).sum())==len(tables['transactions']),'Transaction mismatch')
        results = {key:read(sql[key]) for key in ['02_cohorts','03_segments','04_experiment']}
        results['plan'] = read('EXPLAIN QUERY PLAN SELECT * FROM customer_metrics')
        answers = [read(q) for q in sql['05_exercises'].split(';') if q.strip()]
        results['exercises'] = pd.concat(answers,axis=1)
    db.close()
    return d, results


def plan(p=.60, delta=.03, power=.80):
    mid = p+delta/2
    return math.ceil(((Z*math.sqrt(2*mid*(1-mid)) + norm.ppf(power)*
                       math.sqrt(p*(1-p)+(p+delta)*(1-p-delta)))/delta)**2)


def effect(summary,metric='retained'):
    by_arm = summary.set_index('arm')
    n,m = by_arm.loc[['control','offer'],'n'].astype(int)
    x,y = by_arm.loc[['control','offer'],metric].astype(int)
    require(min(x,y,n-x,m-y)>=10,'Large-sample interval inappropriate')
    a,b = x/n,y/m
    se = math.sqrt(a*(1-a)/n+b*(1-b)/m)
    pooled = (x+y)/(n+m)
    z = (b-a)/math.sqrt(pooled*(1-pooled)*(1/n+1/m))
    return dict(control=a,offer=b,diff=b-a,lo=b-a-Z*se,hi=b-a+Z*se,
                se=se,p=float(2*norm.sf(abs(z))),n0=n,n1=m,x0=x,x1=y)


def economics(lift,harm,cost=9,margin=300,limit=.01):
    lo,net,hi = (float(margin*lift[k]-cost) for k in ['lo','diff','hi'])
    return dict(cost=cost,margin=margin,lo=lo,net=net,hi=hi,break_even=cost/margin,
                passes=bool(lo>0 and harm['hi']<limit))


def analyze(d,results):
    overall = results['04_experiment']
    lift = effect(overall)
    harm = effect(overall,'opt_out')
    segments = {s:effect(df) for s,df in results['03_segments'].groupby('segment')}
    small,big = segments['1-2'],segments['3+']
    gap = small['diff']-big['diff']
    se = math.hypot(small['se'],big['se'])
    interaction = dict(diff=gap,lo=gap-Z*se,hi=gap+Z*se,p=2*norm.sf(abs(gap/se)))
    means = d.groupby('arm').first_tx.agg(['mean','var'])
    balance = (means.loc['offer','mean']-means.loc['control','mean'])/math.sqrt(means['var'].mean())
    results['economics'] = pd.DataFrame([economics(lift,harm,c,m)
        for m in [200,300,400] for c in [5,9,15]])
    return dict(retention=lift,optout=harm,economics=economics(lift,harm),segments=segments,
                interaction=interaction,planned_per_arm=plan(),baseline_smd=balance,
                cohorts=results['02_cohorts'].to_dict('records'))


def risk_model(d,results):
    # Model inactivity without an offer. Use only data visible by the end of day 30.
    controls=d[d.arm=='control']
    train=controls[controls.signup_month=='2026-01']
    test=controls[controls.signup_month=='2026-03']
    x=train[FEATURES].to_numpy(float)
    xt=test[FEATURES].to_numpy(float)
    y=1-train.retained.to_numpy()
    yt=1-test.retained.to_numpy()
    mu,sd=x.mean(0),x.std(0)
    model = LogisticRegression(solver='lbfgs', tol=1e-9).fit((x - mu) / sd, y)
    probs=model.predict_proba((xt-mu)/sd)[:,1]
    beta=model.coef_[0]/sd
    # Exact interventional linear SHAP on the log-odds scale using train means.
    base=float(model.intercept_[0])
    phi=(xt-mu)*beta
    require(np.allclose(expit(base+phi.sum(1)),probs),'Attribution sum mismatch')
    rng=np.random.default_rng(123)
    idx=[rng.integers(len(yt),size=len(yt)) for _ in range(400)]
    auc_ci=np.quantile([roc_auc_score(yt[i],probs[i]) for i in idx],[.025,.975])
    scores=test[['customer_id']+FEATURES].copy()
    scores['inactive']=yt
    scores['risk']=probs
    for i,f in enumerate(FEATURES):
        scores['shap_'+f]=phi[:,i]
    results['march_scores']=scores
    # Keep tied predictions together. Not all five bins need to be equally sized.
    results['calibration']=scores.groupby(pd.qcut(scores.risk,5,duplicates='drop'),observed=True).agg(
        n=('inactive','size'),forecast=('risk','mean'),actual=('inactive','mean')).reset_index(drop=True)
    return dict(train_n=len(train),test_n=len(test),train_rate=y.mean(),test_rate=yt.mean(),
        auc=roc_auc_score(yt,probs),auc_lo=auc_ci[0],auc_hi=auc_ci[1],ap=average_precision_score(yt,probs),
        brier=brier_score_loss(yt,probs),baseline_brier=brier_score_loss(yt,np.full(len(yt),y.mean())),
        base_logit=base,features=FEATURES,train_mean=mu.tolist(),coef_raw=beta.tolist(),
        mean_abs_shap=np.abs(phi).mean(0).tolist(),calibration=results['calibration'].to_dict('records'))


def run(root=ROOT):
    tables=simulate()
    audit=validate(tables)
    sql={p.stem:p.read_text(encoding='utf8') for p in (root/'sql').glob('0*.sql')}
    d,results=query_tables(tables,sql)
    report=analyze(d,results)
    report['audit']=audit
    report['model']=risk_model(d,results)
    results['customer_metrics']=d
    for folder,frames in [('data',tables),('results',results)]:
        (root/folder).mkdir(exist_ok=True)
        for name,df in frames.items():
            df.to_csv(root/folder/(name+'.csv'),index=False)
    # Convert the undefined first-month LAG to JSON null.
    report['cohorts']=json.loads(results['02_cohorts'].to_json(orient='records',double_precision=14))
    data=json.dumps(report,indent=2,allow_nan=False)
    (root/'results'/'study.json').write_text(data,encoding='utf8')
    html=(root/'assets'/'dashboard.template.html').read_text(encoding='utf8')
    (root/'Retention_Dashboard.html').write_text(html.replace('__STUDY__',data),encoding='utf8')
    return report


if __name__=='__main__':
    study=run()
    print('Wrote data, results and dashboard.')
    print('Net contribution in INR',study['economics'])
    print('March AUC',study['model']['auc'])
