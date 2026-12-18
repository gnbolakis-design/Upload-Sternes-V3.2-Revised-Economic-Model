"""Independent daily water-balance implementation; original V1 model remains intact.
Net-day equations: WATERSENS/NTUA Cistern Sizing Tool, G.-Fivos Sargentis.
https://users.ntua.gr/material/Cistern_Sizing_Tool/index.html
"""
from datetime import date, timedelta
from math import isfinite
from collections import defaultdict
from model import rainfall, select_tank


def run_balance(p, mode=1, tanks=None, *, method='legacy', series=None, monthly=None):
    if mode not in (1,2,3) or method not in ('legacy','net'): raise ValueError('Μη έγκυρη μέθοδος.')
    v=select_tank(p.requested,tanks)['capacity']
    if not all(isfinite(x) and x>=0 for x in (p.roof,p.people,p.daily)) or not all(0<=x<=1 for x in (p.runoff,p.efficiency,p.initial_rain)): raise ValueError('Μη έγκυρες είσοδοι.')
    historical=series is not None
    if not historical:
        dates=[date(2001,1,1)+timedelta(days=i) for i in range(365)]
        series=list(zip(dates,rainfall(p)))
    else: series=list(series)
    if not series: raise ValueError('Δεν υπάρχουν ημερήσια δεδομένα.')
    if any(b[0]-a[0]!=timedelta(days=1) for a,b in zip(series,series[1:])): raise ValueError('Η χρονοσειρά πρέπει να είναι συνεχόμενη.')
    if monthly is not None and (len(monthly)!=12 or any(not isfinite(x) or x<0 for x in monthly)): raise ValueError('Μη έγκυρη μηνιαία κατανάλωση.')
    inputs=[]
    for dt,mm in series:
        if mm is not None and (not isfinite(mm) or mm<0): raise ValueError('Μη έγκυρη βροχόπτωση.')
        inputs.append((dt,mm,(mm or 0)*p.roof*p.runoff*p.efficiency/1000,p.people*(p.daily if monthly is None else monthly[dt.month-1])/1000))
    def rain_step(s,r,d):
        available=s+r
        if method=='legacy':
            overflow=max(0,available-v); available=min(v,available); used=min(d,available); end=available-used
        else:
            used=min(d,available); remaining=available-used; overflow=max(0,remaining-v); end=min(v,remaining)
        return end,used,overflow
    # Synthetic periodic year: exact fixed point of the annual storage map, or fixed point of linear mixing.
    if historical or p.first_year:
        r0=v*p.initial_rain
    elif mode==2:
        a,b=1.,0.
        for _,_,r,d in inputs:
            take=min(d,v); factor=1-take/v; a*=factor; b=b*factor+min(r,take)
        r0=min(v,b/(1-a)) if a<1 else 0.
    else:
        r0=v if sum(x[2] for x in inputs)>=sum(x[3] for x in inputs) else 0.
        for _,_,r,d in inputs:r0=rain_step(r0,r,d)[0]
    s0=v if mode==2 else r0
    fill=v-r0 if mode==2 and (historical or p.first_year) else 0.
    s,rs=s0,r0; records=[]
    for t,(dt,mm,r,d) in enumerate(inputs,1):
        start,start_r=s,rs
        if mode==2:
            take=min(d,v); used=rs*take/v; kept=min(r,take); overflow=max(0,r-kept)
            mains=max(0,d-take)+max(0,take-kept); s=v; rs=max(0,rs-used+kept); net_used=d-used; unmet=0.
        else:
            s,used,overflow=rain_step(s,r,d); rs=s; gap=max(0,d-used)
            mains=gap if mode==1 else 0.; net_used=mains; unmet=gap if mode==3 else 0.
        records.append(dict(day=t,date=dt.isoformat(),year=dt.year,rain_mm=mm,inflow=r,demand=d,start=start,start_rain=start_r,used=used,mains=mains,overflow=overflow,storage=s,rain_stock=rs,network_consumed=net_used,unmet=unmet,rain_shortfall=max(0,d-used)))
    keys=['inflow','demand','used','mains','overflow','network_consumed','unmet']
    agg={k:sum(x[k] for x in records) for k in keys}; delivered=agg['demand']-agg['unmet']; groups=defaultdict(list)
    for row in records:groups[row['year']].append(row)
    annual=[]
    for year,rows in groups.items():
        a={k:sum(x[k] for x in rows) for k in keys}; a.update(year=year,days=len(rows),rain_mm=sum(x['rain_mm'] or 0 for x in rows),missing_days=sum(x['rain_mm'] is None for x in rows),rain_failure_days=sum(x['rain_shortfall']>1e-7 for x in rows),days_without_mains=sum(x['mains']<1e-7 for x in rows),coverage=100*a['used']/a['demand'] if a['demand'] else 0)
        annual.append(a)
    n=len(annual); mean_d=agg['demand']/len(records)
    agg.update(capacity=v,initial_stock=s0,initial_rain=r0,initial_fill=fill,total_mains=agg['mains']+fill,final_stock=s,final_rain=rs,min_stock=min(x['storage'] for x in records),days_without_mains=sum(x['mains']<1e-7 for x in records),rain_failure_days=sum(x['rain_shortfall']>1e-7 for x in records),max_mains=max(x['mains'] for x in records),coverage=agg['used']/agg['demand'] if agg['demand'] else 0,water_balance=s0+agg['inflow']+agg['mains']-delivered-agg['overflow']-s,rain_balance=r0+agg['inflow']-agg['used']-agg['overflow']-rs,autonomy=v/mean_d if mean_d else None,records=records,annual=annual,years=n,historical=historical)
    return agg


def annual_for_cost(h):
    """Existing V1 cost function expects annual volumes. Initial fill is not recurrent."""
    out=dict(h)
    for k in ('inflow','demand','used','mains','overflow','network_consumed','unmet'):
        out[k]=h[k]/h['years']
    out['demand']-=out['unmet'] # pump only delivered water in no-network case
    return out


def dry_stats(series,threshold=1.):
    """Longest run across years and mean annual longest; missing breaks runs, not zero."""
    longest=run=0; by=defaultdict(int); prev=None
    for dt,mm in series:
        if prev is None or prev!=dt.year: yearly=0
        if mm is not None and mm<threshold:
            run+=1; yearly+=1
        else:run=yearly=0
        longest=max(longest,run); by[dt.year]=max(by[dt.year],yearly); prev=dt.year
    return longest,sum(by.values())/len(by) if by else 0
