"""Daily balance and cost model translated from workbook V8. No external dependencies."""
from dataclasses import dataclass, replace
from math import ceil, pi, sqrt, isfinite
import json
from pathlib import Path
DATA=json.loads(Path(__file__).with_name('v8_data.json').read_text(encoding='utf-8'))
DEFAULT_PRICES={p['row']:p['value'] for p in DATA['prices']}
DEFAULT_COST={p['row']:p['value'] for p in DATA['settings']}
@dataclass(frozen=True)
class Inputs:
    rain:float=600; dry:int=180; roof:float=150; requested:float=12
    people:int=4; daily:float=150; runoff:float=.8; efficiency:float=1
    interval:int=7; first_year:bool=False; initial_rain:float=0

def select_tank(requested,tanks=None):
    tanks=DATA['tanks'] if tanks is None else tanks
    matches=[x for x in tanks if x['capacity']>=requested]
    if requested<3 or not matches: raise ValueError('Χωρητικότητα εκτός καταλόγου (3–65 m³).')
    return min(matches,key=lambda x:x['capacity'])

def rainfall(p):
    if not (0<=p.dry<=365 and p.interval>=1 and 0<=p.runoff<=1 and 0<=p.efficiency<=1 and 0<=p.initial_rain<=1 and min(p.rain,p.roof,p.people,p.daily)>=0):raise ValueError('Μη έγκυρες υδρολογικές είσοδοι.')
    if p.dry==365 and p.rain>0:raise ValueError('365 ημέρες ανομβρίας δεν συμβιβάζονται με θετική βροχόπτωση.')
    days=[t for t in range(1,366) if t>p.dry and (t==365 or (t-p.dry-1)%p.interval==0)]
    mm=p.rain/len(days) if days else 0
    return [mm if t in days else 0 for t in range(1,366)]

def simulate(p,mode=1,tanks=None):
    if mode not in (1,2):raise ValueError('Μη έγκυρη στρατηγική')
    v=select_tank(p.requested,tanks)['capacity']; d=p.people*p.daily/1000
    mm=rainfall(p); rain=[x*p.roof*p.runoff*p.efficiency/1000 for x in mm]
    if mode==1:
        r0=v*p.initial_rain if p.first_year else (v if sum(rain)>=365*d else 0)
        if not p.first_year:
            # V8 closed-form annual fixed point: one pass from the chosen extreme.
            for r in rain:r0=max(0,min(v,r0+r)-d)
        s0=r0; fill=0
    else:
        s0=v; fill=v*(1-p.initial_rain) if p.first_year else 0
        take=min(d,v); factor=1-take/v
        if p.first_year:r0=v*p.initial_rain
        elif d==0:r0=0
        else:
            end=0
            for r in rain:end=end*factor+min(r,take)
            r0=min(v,end/max(1e-12,1-factor**365))
    s=s0; rstock=r0; records=[]
    for t,(r,depth) in enumerate(zip(rain,mm),1):
        start=s; start_r=rstock
        if mode==1:
            overflow=max(0,s+r-v); available=min(v,s+r); used=min(d,available)
            mains=max(0,d-used); s=max(0,available-used); rstock=s
        else:
            take=min(d,v); used=rstock*take/v; kept=min(r,take); overflow=max(0,r-kept)
            mains=max(0,d-take)+max(0,take-kept); s=v; rstock=max(0,rstock-used+kept)
        records.append(dict(day=t,rain_mm=depth,inflow=r,demand=d,start=start,start_rain=start_r,used=used,mains=mains,overflow=overflow,storage=s,rain_stock=rstock))
    agg={k:sum(x[k] for x in records) for k in ['inflow','demand','used','mains','overflow']}
    agg.update(capacity=v,initial_stock=s0,initial_rain=r0,initial_fill=fill,total_mains=agg['mains']+fill,final_stock=s,final_rain=rstock,min_stock=min(x['storage'] for x in records),days_without_mains=sum(x['mains']<1e-7 for x in records),max_mains=max(x['mains'] for x in records),coverage=agg['used']/agg['demand'] if agg['demand'] else 0,network_consumed=agg['demand']-agg['used'],water_balance=s0+agg['inflow']+agg['mains']-agg['demand']-agg['overflow']-s,rain_balance=r0+agg['inflow']-agg['used']-agg['overflow']-rstock,autonomy=v/d if d else None,records=records)
    return agg

def cost(p,h,settings=None,prices=None,tanks=None,pumps=None):
    c={**DEFAULT_COST,**(settings or {})}; b={**DEFAULT_PRICES,**(prices or {})}; pumps=DATA['pumps'] if pumps is None else pumps
    v=h['capacity']; tank=select_tank(p.requested,tanks); l,w,z=(tank[k] for k in ['length','width','height'])
    q,head=c[46],c[47]
    eligible=[x for x in pumps if 0<q<=x['flow'] and 0<head<=x['head']]
    if not eligible: raise ValueError('Δεν υπάρχει κατάλληλη αντλία στον κατάλογο για αυτή την παροχή/πίεση.')
    pump=min(eligible,key=lambda x:x['price']); roofmode=int(c[21]); advanced=c[19]
    if b[74]<=0 or b[94]<=0 or b[104]<=0 or b[39]<=0:raise ValueError('Οι παροχές, η χωρητικότητα φορτηγού, η επιφάνεια αναφοράς και η διάρκεια αντλίας πρέπει να είναι θετικές.')
    low=q<=b[73]; uvn=1 if low else max(1,ceil(q/b[74])); uvprice=b[71] if low else b[72]*uvn; uvpower=b[75] if low else b[76]*uvn; lamp=b[77] if low else b[78]*uvn
    area=p.roof*c[11]; basearea=(l+2*c[12])*(w+2*c[12]); excavation=basearea*(z+c[13]); bedding=basearea*c[13]; backfill=max(0,excavation-bedding-v*b[50]); removed=max(0,excavation*(1-b[93])); earth=removed*b[92]*b[91]+ceil(removed/b[94])*b[95]+bedding*b[97]+backfill*b[49]+b[11]+b[51]
    cap={4:area*({1:b[85],2:b[84],3:0}[roofmode]),5:area*({1:b[5],2:b[82],3:b[83]}[roofmode]),6:area*b[6] if roofmode!=3 else 0,7:area*b[7] if roofmode!=3 else 0,8:c[14]*b[8],9:c[15]*b[9],10:tank['price'],11:excavation*b[10],12:earth,13:b[12],14:b[13] if p.roof<=200 else b[14] if p.roof<=500 else b[15],15:pump['price']+b[69]+b[70]+b[81]+uvprice,16:b[17],17:b[18],18:b[19]+b[43],19:b[20]+c[16]*b[44],20:sum(b[i] for i in range(21,25))+b[101]+b[102],21:b[45],22:advanced*sum(b[i] for i in range(55,61)),23:b[86]+max(0,v-5)*b[87]}
    capex=sum(cap.values()); pumped=h['demand'] if c[48] else min(h['used'],h['demand']); energy=pumped*pump['power']/pump['flow']*b[35]
    op={28:b[25],29:lamp,30:b[27]*b[28],31:b[29]*b[30],32:b[31]+b[32]*p.roof/b[104]+b[34],33:energy,34:c[17]*365*uvpower*b[35],35:advanced*(b[61]+b[62]+min(h['used'],h['demand'])*b[79]*b[35]+b[64])}; opex=sum(op.values())
    clean=b[33]+(pi*l*sqrt(w*z)+pi*w*z/2)*b[98]; roofperiod=b[40] if roofmode==1 else b[88]; roofcost=sum(cap[i] for i in range(4,8)); pumpcost=pump['price']+b[46]
    # Intentional correction: same roof renewal logic for nominal and discounted cash flows (V8 had inconsistent formulas).
    def schedule(years):
        data=[]
        for y in range(1,int(years)+1):
            due=lambda period: period>0 and y<years and abs(y/period-round(y/period))<1e-9
            repl=(pumpcost if due(b[39]) else 0)+(roofcost if c[20] and roofmode!=3 and due(roofperiod) else 0)+(clean if due(b[80]) else 0)+(b[100] if due(b[99]) else 0)
            cash=opex+repl; data.append(dict(year=y,opex=opex,replacements=repl,cash=cash,pv=cash/(1+c[30]/100)**y))
        return data
    sched=schedule(c[9]); ds=schedule(c[31]); total=capex+sum(x['cash'] for x in sched); pv=capex+sum(x['pv'] for x in ds); nominal_alt=capex+sum(x['cash'] for x in ds)
    cats=[sum(cap[i] for i in range(4,8)),sum(cap[i] for i in [10,11,12,23]),sum(cap[i] for i in [8,9,13,19,21]),sum(cap[i] for i in [14,15,16,17,18,22])+b[21],sum(b[i] for i in [22,23,24,101,102]),sum(x['cash'] for x in sched)]
    # Cost / rain volume is a new indicator, matched time basis. Do not extrapolate first-year storage.
    denom=sum(h['used']/(1+c[30]/100)**x['year'] if c[29] else h['used'] for x in ds)
    return dict(capex=capex,opex=opex,total=total,pv=pv,nominal_alt=nominal_alt,selected=pv if c[29] else nominal_alt,unit_cost=(pv if c[29] else nominal_alt)/denom if denom>0 and not p.first_year else None,replacements=sum(x['replacements'] for x in sched),categories=cats,cap_rows=cap,op_rows=op,schedule=ds,pump=pump['name'],uv='VIQUA VH200' if low else f'{uvn} × VIQUA VH410',uv_parallel=uvn>1,excavation=excavation,clean=clean)
