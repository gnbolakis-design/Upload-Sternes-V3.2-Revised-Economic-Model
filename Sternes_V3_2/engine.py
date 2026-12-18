"""V3 preliminary scenario engine. indicative final-consumer EUR (see cost_sources.csv). Not a design approval."""
from dataclasses import replace
from datetime import date,timedelta
from math import ceil,sqrt,isfinite
from copy import deepcopy
from collections import defaultdict
from model import Inputs, DATA, rainfall
from cost_reference import *

CATEGORIES=['Στέγη και επιφάνεια συλλογής','Στέρνα και χωματουργικά','Υδραυλικές και ηλεκτρολογικές εγκαταστάσεις','Εξοπλισμός και συστήματα επεξεργασίας','Μελέτες, αναλύσεις και αδειοδοτήσεις','Λειτουργία, συντήρηση και αντικαταστάσεις']
# Prior project catalog; missing model-specific quantities are explicit editable estimates.
# q = net production at rated water quality, not max hydraulic flow. power W.
def item(group,name,price,q=1000,life=10,h=0,e=0,power=0,standby=0,parts=0,period=1,service=0,wash=0,washes=0,recovery=1,head=0,source='Προηγούμενη έρευνα / παραδοχές',estimate=False,chem=0,part_h=0,part_e=0):
    return dict(group=group,name=name,price=price,q=q,life=life,h=h,e=e,power=power,standby=standby,parts=parts,period=period,service=service,wash=wash,washes=washes,recovery=recovery,head=head,source=source,estimate=estimate,chem=chem,part_h=part_h,part_e=part_e)
CAT=[
item('sediment','Διπλό Big Blue 20″ 20/5 μm',237.08,3,10,1,0,parts=52.08,period=.5,head=3,source='Filtro κατάλογος 2024 + εκτίμηση παροχής',estimate=True,part_h=.25),
item('screen','Palaplast 3384/0123',4.19,8,10,1,0,parts=4.19,period=5,head=1,estimate=True),
item('uv','VIQUA VH200',631.53,1.6,10,1,1,35,35,143.84,1,head=1,source='VIQUA / V8, 40 mJ/cm² υπό προϋποθέσεις UVT',part_e=.5),
item('uv','VIQUA VH410',765.17,3.3,10,1,1,60,60,140.03,1,head=1,source='VIQUA / V8, 40 mJ/cm² υπό προϋποθέσεις UVT',part_e=.5),
item('carbon','Filtro Big Blue',194.68,1.5,10,1,0,parts=74.4,period=.5,head=2,estimate=True,part_h=.5),
item('turbidity','WATEX MQ13',286.44,1,15,1,0,parts=60,period=5,wash=.2,washes=12,head=3,estimate=True,part_h=1),
item('turbidity','WATEX CTQ13',620.62,2,15,1,1,10,3,80,5,40,.25,12,1,3,estimate=True,part_h=1),
item('uf','WATEX UF2000',252.34,2,10,1,1,parts=100,period=5,head=4,recovery=.95,estimate=True,part_h=1),
item('iron','WATEX CMB13',954.8,1,15,1,1,10,10,180,5,40,.270,12,1,4,source='WATEX: 1 m³/h, πλύση 270 L / 2.6 m³/h; κόστος μέσου εκτίμηση',estimate=True,part_h=1),
item('iron','WATEX CMG13',1125.01,2,15,1,1,3,3,200,5,40,.480,12,1,4,source='WATEX: 2 m³/h, πλύση 480 L / 4 m³/h; κόστος μέσου/χημικών εκτίμηση',estimate=True,chem=60,part_h=1),
item('iron','OXYGON Birm 43 L',1433.18,2,15,1,1,5,3,160,5,40,.4,12,1,4,estimate=True),
item('nitrate','Ρητίνη LanLang TA465D 25 L + δοχείο/κεφαλή (εκτίμηση)',650,.8,15,3,1,5,3,263.78,5,40,.15,12,1,4,estimate=True,chem=50,part_h=1),
item('arsenic','Hidromar 1.2 m³/h',3617.23,1.2,15,3,1,parts=600,period=2,service=80,head=4,estimate=True,part_h=1,source='Προηγούμενη έρευνα, τιμή με ΦΠΑ – απαιτείται εξομοίωση'),
item('pfas','Mam Nature Essential (υπό επιβεβαίωση ρύπων)',1090,2,10,3,0,parts=240,period=1,head=3,estimate=True,part_h=1),
item('ro','RO οικιακή κεντρική μονάδα – εκτίμηση',1200,.25,10,4,2,250,2,250,3,80,recovery=.60,head=5,estimate=True,part_h=2,part_e=.5),
item('ph','Schaller CL-30',680,1.5,15,3,1,parts=100,period=1,head=2,estimate=True,part_h=.5),
item('chlorine','Δοσομετρική χλωρίωσης – εκτίμηση',350,3,10,3,2,20,2,60,3,40,head=1,estimate=True,chem=50,part_h=.5),
item('quality','Συσκευή παρακολούθησης ποιότητας – εκτίμηση',300,1000,8,1,2,3,3,50,1,40,estimate=True),
item('integrated','Ολοκληρωμένη μονάδα – εκτίμηση, απαιτεί δήλωση κάλυψης',3000,1.5,10,5,3,80,10,200,1,80,head=5,estimate=True),
item('level','Speidel SmartLevel',251.26,1000,10,0,1,2,2,10,2,estimate=True,source='V8 / Speidel'),
item('meter','Παλμικό υδρόμετρο ¾″',43.08,2.5,10,1,.5,estimate=True,source='V8 / Waterfiltration.ie'),
item('mainsmeter','Παλμικό υδρόμετρο δικτύου ¾″',43.08,2.5,10,1,.5,estimate=True),
item('rainmeter','WH-SP-RG',31.11,1000,8,0,1,parts=5,period=2,estimate=True),
item('logger','INEO-SENSE ESG Logger',79,1000,8,0,1,parts=15,period=3,estimate=True),
item('plc','Siemens LOGO! + Mean Well',149.13,1000,10,0,3,5,5,estimate=True),
item('gateway','Συμβατό gateway – εκτίμηση',150,1000,8,0,2,5,5,estimate=True),
item('float','Πλωτηροδιακόπτης – εκτίμηση',25,1000,8,.5,1,estimate=True),
item('refill','INTEWA Supplemental Supply ½″',328.6,2.9,10,1,1,10,1,35,5,20,estimate=True,source='INTEWA τιμή/μέγιστη παροχή, ισχύς και ανταλλακτικά εκτίμηση'),
item('refill','INTEWA Supplemental Supply 1″',403,11,10,1,1,10,1,45,5,20,estimate=True),
]
LABELS={'sediment':'Μηχανικά φίλτρα ιζημάτων','screen':'Φίλτρο σίτας άρδευσης','uv':'Απολύμανση UV','carbon':'Ενεργός άνθρακας','turbidity':'Φίλτρο θολότητας','uf':'Υπερδιήθηση UF','iron':'Αποσιδήρωση / απομαγγανίωση','nitrate':'Ιοντοανταλλαγή νιτρικών','arsenic':'Προσρόφηση αρσενικού','pfas':'PFAS / ειδικοί ρύποι','ro':'Αντίστροφη όσμωση RO','ph':'Ρύθμιση pH','chlorine':'Χλωρίωση','quality':'Παρακολούθηση ποιότητας','integrated':'Ολοκληρωμένη μονάδα','level':'Ψηφιακή στάθμη','meter':'Μέτρηση κατανάλωσης','mainsmeter':'Μέτρηση αναπλήρωσης','rainmeter':'Βροχόμετρο','logger':'Καταγραφή παλμών','plc':'PLC','gateway':'Τηλεμετρία','float':'Πλωτηροδιακόπτης','refill':'Αναπλήρωση'}
ADDONS=['sediment','uv','carbon','turbidity','uf','iron','nitrate','arsenic','pfas','ro','ph','chlorine','quality','integrated']
SENSORS=['level','meter','mainsmeter','rainmeter','logger','plc','gateway','float']
STUDIES={'Τεχνική μελέτη':5,'Υδραυλική μελέτη':4,'Ηλεκτρολογική μελέτη':3,'Στατική μελέτη':8,'Γεωτεχνική αξιολόγηση':6,'Μελέτη επεξεργασίας':5,'Υγειονομική αξιολόγηση':5,'Φάκελος αδειοδότησης':4,'Επίβλεψη':3}
QCURVE=[1.2,1.8,2.4,3,3.6,4.2,4.8]
DAB=[('DAB Divertron 650',670,[26.8,24.7,22.2,19.8,16.4,12.5,8.2]),('DAB Divertron 900',721,[40.9,37.8,34.1,30.2,25.3,19.8,13.6]),('DAB Esybox Mini3',1082,[55,49,39,31,23,14,4])]
DEFAULT=dict(use='human',uses=['WC'],roof_mode='existing',roof_unit=11.86,roof_product='AQUAMAT-FLEX',roof_factor=1.,roof_fraction=1.,roof_quote=0.,roof_life=10,roof_renew=True,roof_clean=0.,roof_clean_freq=1.,tank_mode='new',tank_existing_op=0.,tank_existing_replacement=0.,tank_remaining=20.,tank_quote=0.,tank_custom=0.,tank_usable=1.,tank_life=30,tank_initial_clean=True,tank_clean_period=5,tank_clean_override=-1.,earth_mode='auto',earth_quote=0.,excavation=25.,margin=.4,bedding=.15,cover=.4,sand=26.5,aggregate=25.8,compact=12.,topsoil=15.,geotextile=3.,density=1.7,disposal=5.25,truck_capacity=8.,truck_rate=50.,truck_hours=1.5,crane_rate=80.,crane_hours=2.,mobilization=248.,reuse_soil=0.,delivery=0.,pipe_mode='auto',pipe_quote=0.,roof_shape='gable',floors=1,downpipes=2,pipe_lengths=[-1.,-1.,15.,20.,5.],pipe_rates=[3.67,4.,6.67,1.38,6.67],fittings=.05,productivity=5.,connect_hours=3.,plumber=40.,electrician=40.,electrical_mode='auto',electrical_quote=0.,cable_length=15.,cable_rate=2.,electric_base=80.,electric_per_device=15.,electric_base_hours=1.,electric_hours_override=-1.,plumbing_hours_override=-1.,q=1.5,pressure=2.,height=3.,loss_head=3.,margin_head=.10,pump_eff=.45,pump_mode='auto',pump_quote=394.35,pump_op=0.,pump_life=10,pump_remaining=10,pump_service=80.,pump_service_period=2,pump_standby=0.,wash_head=10.,first_flush=.5,first_flush_mode='auto',first_flush_price20=75.04,first_flush_price40=79.84,leaf_price=1.45,filter_eff=.9,collection_existing=False,collection_op=0.,collection_replacement=0.,collection_remaining=10.,refill_hours=8.,mains_available=2.9,refill_enabled=True,addons=[],sensors=[],basic_mode='auto',basic_op=0.,basic_replacement=0.,basic_remaining=10,integrated_covers=[],overrides={},catalog=deepcopy(CAT),peak_min=20.,production_hours=8.,buffer_usable=.8,buffer_price_l=.65,buffer_min_price=100.,buffer_life=20,buffer_mode='auto',buffer_quote=0.,buffer_replacement=0.,buffer_op=0.,buffer_h=3.,buffer_e=1.,buffer_pump_mode='auto',buffer_pump_price=394.35,buffer_pump_op=0.,buffer_pump_remaining=10.,buffer_remaining=20,studies=[],study_rate=60.,study_overrides={},initial_basic=1,initial_full=1,initial_special=0.,lab_basic=120.,lab_full=600.,permit=0.,routine=1.,extended_period=5.,special_annual=0.,energy=.2,discount=1.5,network_tariff=0.,extra_annual=0.,vat=0.,approval=False)

DEFAULT.update(tank_type='plastic_below',tank_price_override=-1.,tank_life=0,tank_initial_clean=False,
    install_base=-1.,install_rate=-1.,existing_gutters=True,existing_inlet=False,existing_distribution=False,existing_overflow=False,
    roof_unit=15.,electrician=35.,electric_base=55.,electric_base_hours=1.,electric_per_device=10.,
    first_flush_mode='auto',leaf_enabled=False,filter_price_override=-1.,quality_problems=[],basic_mode='auto',
    q_mode='auto',q=1.5,buffer_mode='auto',buffer_type='plastic_above',buffer_install_override=-1.,
    buffer_custom=0.,buffer_price_l=.65,buffer_h=1.,buffer_e=0.,buffer_peak_count=1,buffer_pipe_length=3.,buffer_pipe_rate=6.67,buffer_clean_override=-1.,buffer_clean_period=5.,
    initial_basic=1,initial_full=0,routine=1.,extended_period=0.,lab_basic=100.,energy=.24,
    pump_service=40.,pump_service_period=2.,pump_quote=489.,buffer_pump_price=489.,
    pump_install_h=2.,pump_install_e=1.,pump_sec=-1.)
def config():return deepcopy(DEFAULT)

def demand_flow(p,c):
    # Editable screening assumption: 1.0 m³/h for 1 person + 1/6 per additional person,
    # 1.5 m³/h at 4 people, rounded upward to 0.25, capped only by declared fixture demand.
    if c['q_mode']=='manual':return c['q']
    return max(1.,ceil((1.+max(0,p.people-1)/6)*4)/4)

def treatment_groups(c):
    base=(['sediment','uv'] if c['use']=='human' else [] if c['uses']==['Άρδευση'] else ['sediment']) if c['basic_mode']=='auto' else []
    groups=list(dict.fromkeys(base+[PROBLEMS[x] for x in c['quality_problems'] if x in PROBLEMS]+c['addons']))
    if 'integrated' in groups:groups=[g for g in groups if g not in c['integrated_covers'] or g=='integrated']
    # order upstream to downstream; UV last
    order=['turbidity','iron','ph','sediment','screen','carbon','nitrate','arsenic','pfas','uf','ro','integrated','chlorine','uv','quality']
    return sorted(groups,key=lambda g:order.index(g) if g in order else len(order))
def clean_cost(v):return 80 if v<=1 else 150 if v<=2 else 250 if v<10 else 350 if v<20 else 450

def tanks_for(c):
    return tank_points(c['tank_type'],c['use'])
def select_tank(p,c):
    if c['tank_mode']=='existing':return p.requested,0.,None
    required=p.requested/c['tank_usable']
    if c['tank_mode']=='quote':
        v=c['tank_custom'] or required
        if v*c['tank_usable']<p.requested-1e-8:raise ValueError('Η ωφέλιμη χωρητικότητα της προσφοράς δεν καλύπτει τη ζητούμενη.')
        return v,c['tank_quote'],None
    v=tank_reference_size(required,c['tank_type'],c['use'])
    pr=c['tank_price_override'] if c['tank_price_override']>=0 else tank_price(v,c['tank_type'],c['use'])
    return v,pr,None

def pump(q,h,c,extra=None):
    if c['pump_mode']=='existing':return 'Υφιστάμενη αντλία',0.,c['pump_quote'],c['pump_remaining'],'Δηλωμένη επάρκεια από χρήστη (και πλύση εφόσον απαιτείται)'
    if c['pump_mode']=='quote':return 'Αντλία προσφοράς',c['pump_quote'],c['pump_quote'],c['pump_life'],'Δηλωμένη επάρκεια από χρήστη (και πλύση εφόσον απαιτείται)'
    if c['pump_mode']=='gravity':
        if h>0 or extra:raise ValueError('Η βαρύτητα δεν καλύπτει το απαιτούμενο μανομετρικό/πλύση.')
        return 'Βαρύτητα',0.,0.,0.,''
    points=[(q,h)]+([extra] if extra else [])
    def dab_fit(qp,hp,heads):
        if qp<QCURVE[0]:return hp<=heads[0]
        if qp>QCURVE[-1]:return False
        for i in range(len(QCURVE)-1):
            if QCURVE[i]<=qp<=QCURVE[i+1]:
                hh=heads[i]+(heads[i+1]-heads[i])*(qp-QCURVE[i])/(QCURVE[i+1]-QCURVE[i]);return hh>=hp
        return False
    cand=[]
    for name,price,heads in DAB:
        if all(dab_fit(qp,hp,heads) for qp,hp in points):cand.append((price*1.24,name,'Παρεμβολή καμπύλης DAB, εκτίμηση τιμής με ΦΠΑ'))
    for x in DATA['pumps'][:3]:
        if all(qp<=x['flow'] and hp<=x['head'] for qp,hp in points):cand.append((x['price']*1.24,x['name'],'Σημείο Q/H από προηγούμενο κατάλογο, απαιτείται επιβεβαίωση καμπύλης'))
    if not cand:raise ValueError('Αντλία εκτός τεκμηριωμένου εύρους· εισάγετε κατάλληλη προσφορά.')
    pr,name,note=min(cand);return name,pr,pr,c['pump_life'],note

def choice(group,required,c,allow_buffer=True):
    rows=[deepcopy(x) for x in c['catalog'] if x.get('group')==group and isinstance(x.get('name'),str) and x['name'].strip() and all(isinstance(x.get(k),(int,float)) and isfinite(x[k]) for k in ('price','q','life','h','e','power','standby','parts','period','service','wash','washes','recovery','head','chem','part_h','part_e'))]
    if not rows:raise ValueError('Λείπει εγγραφή '+group)
    o=c['overrides'].get(group,{})
    if o.get('model'):rows=[x for x in rows if x['name']==o['model']] or rows
    # Custom/existing records preserve rated capacity; override applies before sizing.
    for x in rows:
        for k in ('price','q','life','h','e','power','standby','parts','period','service','wash','washes','recovery','head','chem','part_h','part_e'):
            if k in o and o[k] is not None:x[k]=o[k]
    fit=[x for x in rows if x['q']>=required]
    if not fit and not allow_buffer:raise ValueError('Ανεπαρκής παροχή: '+LABELS.get(group,group))
    x=min(fit,key=lambda x:x['price']) if fit else min(rows,key=lambda x:(-x['q'],x['price']));x.update(mode=o.get('mode','auto'),annual_override=o.get('annual_override'),remaining=o.get('remaining',x['life']),replacement=o.get('replacement',x['price']),labor_included=o.get('labor_included',False))
    x['replace_h']=x['h'];x['replace_e']=x['e']
    if x['mode']=='existing':x['price']=0.;x['h']=x['e']=0.
    if x['labor_included']:x['h']=x['e']=0.
    if not 0<x['recovery']<=1 or x['q']<=0 or not isfinite(x['price']) or x['price']<0 or x['life']<=0 or x['period']<=0:raise ValueError('Μη έγκυρη απόδοση/παροχή '+x['name'])
    return x

def hydro(p,mode,cap,c,series=None,monthly=None,recovery=1.,wash=0.,production=None):
    if cap<=0:raise ValueError('Μη θετική ωφέλιμη χωρητικότητα')
    if series is None:series=[(date(2001,1,1)+timedelta(days=i),mm) for i,mm in enumerate(rainfall(p))]
    inputs=[];prevwet=False; ff=0 if c['first_flush_mode']=='none' else max(0,c['first_flush']*p.roof/1000)
    # actual capacity of commercial first flush, 20/40 L per branch; round up.
    if c['first_flush_mode']=='auto' and ff>0:
        branches=max(1,c['downpipes']);ff=ceil(ff*1000/branches/20)*20*branches/1000
    for dt,mm in series:
        wet=(mm or 0)>0;raw=(mm or 0)*p.roof*p.runoff*p.efficiency/1000
        discard=min(raw,ff) if wet and not prevwet else 0.;prevwet=wet
        net=(raw-discard)*c['filter_eff'];d=p.people*(monthly[dt.month-1] if monthly else p.daily)/1000
        inputs.append((dt,raw,discard,net,d))
    mean_days=len(inputs)/len(set(t[0].year for t in inputs))
    def run(start,keep=False):
        s=cap if mode==2 else start;rs=start; out=[]
        for dt,raw,discard,r,d in inputs:
            # Daily aggregate approximation, treatment losses attributed proportionally to rain/mains.
            w=wash/mean_days; need=d/recovery+w if d>0 else w
            if mode==2:
                take=min(need,cap); rainraw=rs*take/cap; kept=min(r,take); overflow=r-kept; mains=need-take+take-kept;rs=max(0,rs-rainraw+kept);s=cap;served=need
            else:
                available=s+r;overflow=max(0,available-cap);available=min(available,cap);rainraw=min(need,available);s=available-rainraw;rs=s;mains=max(0,need-rainraw) if mode==1 else 0.;served=rainraw+mains
            frac=min(1.,served/need) if need else 0.; rainfraction=rainraw/served if served else 0.
            delivered=d*frac;used=delivered*rainfraction;loss=served-delivered
            if keep:out.append(dict(date=dt.isoformat(),year=dt.year,inflow=r,roof_runoff=raw,first_flush=discard,prefilter_loss=raw-discard-r,demand=d,used=used,delivered=delivered,mains=mains,network_consumed=delivered-used,overflow=overflow,storage=s,rain_stock=rs,rain_raw=rainraw,raw_processed=served,loss=loss,rain_loss=loss*rainfraction,unmet=d-delivered))
        return rs,out
    start=0.
    # Warm up repeating whole climate sequence; no free initial rain in annual mean.
    for _ in range(50):
        end,_=run(start)
        if abs(end-start)<1e-8:break
        start=end
    final,rows=run(start,True); annual=[]; keys=['inflow','roof_runoff','first_flush','prefilter_loss','demand','used','delivered','mains','network_consumed','overflow','rain_raw','raw_processed','loss','rain_loss','unmet']; groups=defaultdict(list)
    for row in rows:groups[row['year']].append(row)
    for y,rr in groups.items():annual.append(dict(year=y,**{k:sum(x[k] for x in rr) for k in keys}))
    avg={k:sum(x[k] for x in annual)/len(annual) for k in keys};avg.update(coverage=avg['used']/avg['demand']*100 if avg['demand'] else 0,utilization=avg['used']/avg['inflow']*100 if avg['inflow'] else 0,max_mains=max(x['mains'] for x in rows),max_demand=max(x['demand'] for x in rows),annual=annual,records=rows,initial_rain=start,final_rain=final,rain_balance=start+sum(x['inflow']-x['rain_raw']-x['overflow'] for x in rows)-final)
    return avg

def evaluate(p,c,mode=1,series=None,monthly=None,details=True):
    if p.requested<=0 or p.roof<0 or c['q']<=0 or mode not in (1,2,3) or not 0<c['tank_usable']<=1 or not 0<=c['filter_eff']<=1 or not 0<c['pump_eff']<=1 or not 0<c['buffer_usable']<=1:raise ValueError('Μη έγκυρα δεδομένα.')
    if c['use']=='other' and not c['uses']:raise ValueError('Επιλέξτε τουλάχιστον μία μη ανθρώπινη χρήση.')
    c=deepcopy(c);c['q']=demand_flow(p,c);lines=[];events=[];annual_ops=[];warnings=[];labor_h=labor_e=0.;devices=0;selected=[]
    def cap(cat,name,amount):
        if not isfinite(amount) or amount<0:raise ValueError('Μη έγκυρο κόστος '+name)
        lines.append(dict(category=cat,name=name,cost=amount))
    def op(name,amount):
        if amount<0 or not isfinite(amount):raise ValueError('Μη έγκυρο OPEX '+name)
        annual_ops.append(dict(name=name,cost=amount))
    def event(name,amount,period,first=None,parent=None,kind='replacement'):
        if amount>0 and period>0:events.append(dict(name=name,cost=amount,period=period,first=period if first is None else first,parent=parent,kind=kind))
    def device(x,volume=0.,hours=None):
        nonlocal labor_h,labor_e,devices
        selected.append(x);cap(3,x['name'],x['price']);labor_h+=x['h'];labor_e+=x['e'];devices+=int(x['e']>0)
        if x.get('estimate'):warnings.append('Εκτιμώμενες παράμετροι: '+x['name'])
        if x['annual_override'] is not None:op(x['name']+' – δηλωμένο OPEX',x['annual_override'])
        else:
            if hours is None:hours=min(8760,volume/x['q']) if x['q']<100 else 8760
            energy=(x['power']*hours+x['standby']*(8760-hours))/1000*c['energy'];op(x['name']+' – ρεύμα',energy)
            op(x['name']+' – συντήρηση/χημικά',x['service']+x['chem'])
            event(x['name']+' – ανταλλακτικά',x['parts']+x['part_h']*c['plumber']+x['part_e']*c['electrician'],x['period'],parent=x['name'],kind='maintenance')
        event(x['name'],x['replacement']+x['replace_h']*c['plumber']+x['replace_e']*c['electrician'],x['life'],x['remaining'])
    v,price,dim=select_tank(p,c); usable=v*c['tank_usable'] if c['tank_mode']!='existing' else v
    tanklife=c['tank_life'] or LIFE[c['tank_type']]
    if c['tank_mode']=='new':
        warnings.append('Δεξαμενή: τιμή αναφοράς αγοράς, όχι συγκεκριμένη προσφορά· απαιτείται έλεγχος υλικού, πρόσβασης και χρήσης.')
        if v>tanks_for(c)[-1][0]:warnings.append('Εκτός εύρους τιμών: γραμμική προέκταση για μία δεξαμενή, απαιτείται επιβεβαίωση εμπορικής διαθεσιμότητας.')
    # roof
    area=p.roof*c['roof_factor']*c['roof_fraction'];roofcost=0 if c['roof_mode']=='existing' else c['roof_quote'] if c['roof_mode']=='quote' else area*c['roof_unit'];cap(0,'Στέγη – '+c['roof_product'],roofcost)
    op('Καθαρισμός στέγης',area*c['roof_clean']*c['roof_clean_freq']);
    if c['roof_renew'] and roofcost:event('Ανανέωση επίστρωσης',roofcost,c['roof_life'])
    cap(1,'Κύρια δεξαμενή',price)
    if c['tank_mode']!='existing':
        cap(1,'Επιπλέον μεταφορά δεξαμενής',c['delivery'])
        if c['earth_mode']=='quote':cap(1,'Εγκατάσταση / χωματουργικά προσφοράς',c['earth_quote'])
        elif c['earth_mode']=='auto':
            cap(1,'Βάση / τοποθέτηση / χωματουργικά / συνήθης μεταφορά',installation(v,c['tank_type'],c['install_base'],c['install_rate']))
            warnings.append('Εγκατάσταση: τυπικό έδαφος και πρόσβαση, χωρίς βράχο, υπόγεια ύδατα ή ειδικές εργασίες.')
        if c['tank_initial_clean']:cap(1,'Αρχικός καθαρισμός',clean_cost(v))
        # Replacement includes installation/earthworks only if actual full renewal estimate selected; conservative use same initial group.
        event('Αντικατάσταση κύριας δεξαμενής',sum(x['cost'] for x in lines if x['category']==1),tanklife)
    else:
        if c['tank_initial_clean']:cap(1,'Αρχικός καθαρισμός',clean_cost(v))
        op('Υφιστάμενη στέρνα – λοιπό OPEX',c['tank_existing_op'])
        event('Υφιστάμενη στέρνα – αντικατάσταση',c['tank_existing_replacement'],tanklife,c['tank_remaining'])
    cc=clean_cost(v) if c['tank_clean_override']<0 else c['tank_clean_override'];event('Καθαρισμός κύριας στέρνας',cc,c['tank_clean_period'],kind='maintenance')
    # Collection
    branches=max(1,c['downpipes']);first=ceil(c['first_flush']*p.roof/branches/20) if c['first_flush_mode']=='auto' else 0
    if first:
        cap(3,'First Flush',branches*((first//2)*c['first_flush_price40']+(first%2)*c['first_flush_price20']));labor_h+=branches*.5*ceil(first/2)
        event('First Flush / εξαρτήματα',branches*((first//2)*c['first_flush_price40']+(first%2)*c['first_flush_price20']),10)
    if not c['collection_existing']:
        if c['leaf_enabled']:cap(3,'Φυλλοπαγίδες',branches*c['leaf_price']);labor_h+=.25*branches
        filters=[(213,79,'3P Basket KF',1,20,30),(213,206,'3P Compact',4,20,71.43),(387,279,'3P VF1',2,20,57.98),(200,315,'WISY WFF100',4,20,167.23),(500,459,'WISY WFF150',4,20,209.24),(3000,4172,'WISY WFF300',4,20,500)]
        eligible=[x for x in filters if p.roof<=x[0] and (x[2]!='3P Basket KF' or (c['use']=='other' and c['uses']==['Άρδευση']))]
        if not eligible:raise ValueError('Επιφάνεια στέγης εκτός καταλόγου προφίλτρων.')
        f=min(eligible,key=lambda x:x[1]);fp=f[1] if c['filter_price_override']<0 else c['filter_price_override'];cap(3,f[2],fp);labor_h+=1.;event(f[2],fp+c['plumber'],f[4]);event(f[2]+' – πλέγμα',f[5]+.5*c['plumber'],15,parent=f[2],kind='maintenance');op('Καθαρισμός προφίλτρου',c.get('filter_clean_cost',0)*f[3]);warnings.append('Προφίλτρο: όριο επιφάνειας καταλόγου, απαιτείται έλεγχος έντασης βροχής/καταλληλότητας.')
    else:
        op('Υφιστάμενη συλλογή',c['collection_op']);event('Υφιστάμενη συλλογή – αντικατάσταση',c['collection_replacement'],20,c['collection_remaining'])
    groups=treatment_groups(c)
    for g in groups:
        if g in QUOTE_ONLY and (c['overrides'].get(g,{}).get('mode') not in ('quote','existing') or not c['overrides'].get(g,{}).get('verified',False)):
            raise ValueError(LABELS[g]+': απαιτείται τεκμηριωμένη οικιακή λύση πλήρους παροχής και δική σας προσφορά ή υπάρχον σύστημα.')
    if 'integrated' in groups:warnings.append('Ελέγξτε την πραγματική κάλυψη διεργασιών της ολοκληρωμένης μονάδας.')
    if c['use']=='human' and c['basic_mode']=='collection_only':raise ValueError('Για ανθρώπινη χρήση επιλέξτε κατάλληλο Basic Plan ή υφιστάμενο σύστημα.')
    if c['quality_problems']:warnings.append('Τα προβλήματα νερού ενεργοποιούν υποψήφιες τεχνολογίες κόστους, όχι εγγύηση απομάκρυνσης ρύπων. Απαιτούνται μετρήσεις και τεχνική επιβεβαίωση.')
    q=c['q'];treat=[choice(g,q,c) for g in groups];rec=1.;wash=0.;netq=float('inf');head_loss=0.
    # Sequential net capacity accounting: bottleneck after downstream recoveries.
    for x in treat:
        if x['group']!='quality':netq=min(netq*x['recovery'],x['q']);rec*=x['recovery'];wash+=x['wash']*x['washes'];head_loss+=x['head']
    if not isfinite(netq):netq=q
    h=hydro(p,mode,usable,c,series,monthly,rec,wash)
    if h['max_demand']>netq*c['production_hours']+1e-8 and groups:raise ValueError('Η ημερήσια παραγωγή επεξεργασίας δεν επαρκεί· αυξήστε δυναμικότητα.')
    buffer=0.;need_buffer=netq<q-1e-8
    if need_buffer:
        if c['buffer_mode']=='none':raise ValueError('Η μονάδα δεν καλύπτει την αιχμή. Αυξήστε τη δυναμικότητα ή ενεργοποιήστε δεξαμενή επεξεργασμένου νερού.')
        peak=min(c['peak_min']/60,h['max_demand']/q) if q else 0
        required=(q-netq)*peak/max(.01,c['buffer_usable'])*1000*c['buffer_peak_count']
        buffer=next((x for x in [100,200,300,500,750,1000,1500,2000,3000,5000] if x>=required),None)
        if buffer is None:raise ValueError('Δεύτερη δεξαμενή εκτός εύρους.')
        if c['buffer_mode'] in ('quote','existing'):
            if c['buffer_custom']<required:raise ValueError('Η δηλωμένη δεύτερη δεξαμενή δεν καλύπτει τη ζητούμενη ωφέλιμη ποσότητα.')
            buffer=c['buffer_custom']
        cost=(max(c['buffer_min_price'],buffer*c['buffer_price_l']) if c['buffer_type']=='plastic_above' else tank_price(buffer/1000,c['buffer_type'],c['use'])) if c['buffer_mode']=='auto' else c['buffer_quote'] if c['buffer_mode']=='quote' else 0.
        bi=0. if c['buffer_mode']=='existing' else (installation(buffer/1000,c['buffer_type']) if c['buffer_install_override']<0 else c['buffer_install_override'])
        if bi:cap(1,'Τοποθέτηση / βάση / χωματουργικά δεύτερης δεξαμενής',bi)
        cap(3,f'Δεύτερη δεξαμενή {buffer} L',cost);warnings.append('Δεύτερη δεξαμενή: ενδεικτική τιμή και μοντέλο μίας αιχμής, απαιτείται επαλήθευση.')
        if c['buffer_mode']!='existing':
            labor_h+=c['buffer_h'];labor_e+=c['buffer_e'];devices+=int(c['buffer_e']>0)
            if c['pipe_mode']!='quote':cap(2,'Πρόσθετες συνδέσεις δεύτερης δεξαμενής',c['buffer_pipe_length']*c['buffer_pipe_rate']*(1+c['fittings']))
        op('Δεύτερη δεξαμενή – δηλωμένο OPEX',c['buffer_op']);
        if c['buffer_mode']!='existing':event('Καθαρισμός δεύτερης δεξαμενής',clean_cost(buffer/1000) if c['buffer_clean_override']<0 else c['buffer_clean_override'],c['buffer_clean_period'],kind='maintenance')
        event('Δεύτερη δεξαμενή',(c['buffer_replacement'] if c['buffer_mode']=='existing' else cost+bi)+c['buffer_h']*c['plumber']+c['buffer_e']*c['electrician'] if c['buffer_mode']!='existing' or c['buffer_replacement']>0 else 0,c['buffer_life'],c['buffer_remaining'] if c['buffer_mode']=='existing' else None)
    if c['basic_mode']=='existing':op('Υφιστάμενο Basic Plan',c['basic_op']);event('Υφιστάμενο Basic Plan',c['basic_replacement'],10,c['basic_remaining'])
    for x in treat:device(x,h['raw_processed'])
    # primary pump operating point and extra pump if buffer. Treatment head is approximation; RO high-pressure pump in unit.
    H=max(0,c['height']+10.2*c['pressure']+c['loss_head']+head_loss);primary_q=q/max(rec,.01) if not need_buffer else netq/max(rec,.01);primary_H=H if not need_buffer else max(5,c['height']+c['loss_head']+head_loss)
    if c['pump_mode']=='gravity':primary_H=max(0,c['height']+10.2*c['pressure']+c['loss_head']+head_loss)
    def pump_line(qp,hp,vol,conf,title,extra=None):
        nonlocal labor_h,labor_e,devices
        name,pr,repl,first,note=pump(qp,hp*(1+c['margin_head']),conf,extra);cap(3,title+' – '+name,pr)
        if note:warnings.append(note)
        if conf['pump_mode'] not in ('existing','gravity'):labor_h+=c['pump_install_h'];labor_e+=c['pump_install_e'];devices+=1
        if conf['pump_mode']=='existing':op(title+' – δηλωμένο OPEX',conf['pump_op'])
        elif conf['pump_mode']!='gravity':
            en=(.002725*hp/max(.01,c['pump_eff']) if c['pump_sec']<0 else c['pump_sec'])*vol+c['pump_standby']*8.76;op(title+' – ρεύμα',en*c['energy']);event(title+' – service',c['pump_service'],c['pump_service_period'],kind='maintenance')
        if repl:event(title+' – αντικατάσταση',repl+c['pump_install_h']*c['plumber']+c['pump_install_e']*c['electrician'],c['pump_life'],first)
        return name
    washq=max([{'WATEX CMB13':2.6,'WATEX CMG13':4.}.get(x['name'],0.) for x in treat] or [0.])
    extra=(washq,c['wash_head']*(1+c['margin_head'])) if washq>0 else None
    if extra:warnings.append('Η κύρια αντλία ελέγχεται και στο χωριστό σημείο παροχής/μανομετρικού πλύσης (μανομετρικό πλύσης παραδοχή).')
    pname=pump_line(primary_q,primary_H,h['raw_processed'],c,'Κύρια αντλία',extra)
    if need_buffer:
        conf=dict(c,pump_mode=c['buffer_pump_mode'],pump_quote=c['buffer_pump_price'],pump_op=c['buffer_pump_op'],pump_remaining=c['buffer_pump_remaining']);pump_line(q,max(0,c['height']+10.2*c['pressure']+c['loss_head']),h['delivered'],conf,'Πρόσθετη αντλία')
    sensor_groups=list(dict.fromkeys(c['sensors']))
    if 'gateway' in sensor_groups and 'logger' not in sensor_groups:sensor_groups.append('logger')
    if need_buffer:
        bs=choice('float',0,c);bs['name']='Δεύτερη δεξαμενή – '+bs['name'];device(bs,h['delivered'])
    if mode!=3:
        rq=h['max_mains']/max(.01,c['refill_hours']);req=max(rq,min(q,h['max_demand']*60/max(1,c['peak_min']))) if mode==1 else rq
        if req>c['mains_available']:raise ValueError('Η διαθέσιμη παροχή δικτύου δεν καλύπτει την αναπλήρωση.')
        x=choice('refill',req,c,False);device(x,h['mains'],h['mains']/max(.01,min(c['mains_available'],x['q'])))
        if mode==2 and 'plc' not in sensor_groups:sensor_groups.append('plc')
        warnings.append('Αναπλήρωση: απαιτείται φυσικός διαχωρισμός και έλεγχος διαθέσιμης παροχής.')
    else:sensor_groups=[g for g in sensor_groups if g!='mainsmeter']
    for g in sensor_groups:device(choice(g,0,c),h['mains'] if g=='mainsmeter' else h['delivered'])
    # hydraulics: lengths can be overridden. Existing means no new pipes, not no device installation.
    if c['pipe_mode']=='auto':
        lengths=list(c['pipe_lengths']);lengths[0]=max(0,(0 if c['roof_shape']=='flat' else (4 if c['roof_shape']=='hip' else 2)*sqrt(p.roof))) if lengths[0]<0 else lengths[0];lengths[1]=branches*c['floors']*3 if lengths[1]<0 else lengths[1]
        if c['existing_gutters']:lengths[0]=lengths[1]=0.
        for i,k in [(2,'existing_inlet'),(3,'existing_distribution'),(4,'existing_overflow')]:
            if c[k]:lengths[i]=0.
        for name,ll,rate in zip(['Οριζόντιες υδρορροές','Κατακόρυφες υδρορροές','Αγωγός προς στέρνα','Δίκτυο χρήσεων','Υπερχείλιση'],lengths,c['pipe_rates']):cap(2,name,ll*rate)
        cap(2,'Εξαρτήματα σωληνώσεων',sum(x*y for x,y in zip(lengths,c['pipe_rates']))*c['fittings']);labor_h+=sum(lengths)/max(.01,c['productivity'])+(c['connect_hours'] if sum(lengths)>0 else 0)
    elif c['pipe_mode']=='quote':cap(2,'Υδραυλικά υλικά και εργασίες προσφοράς',c['pipe_quote']);labor_h=0
    if c['plumbing_hours_override']>=0:labor_h=c['plumbing_hours_override']
    cap(2,'Εργατικά υδραυλικού',labor_h*c['plumber'])
    if c['electrical_mode']=='auto':
        if devices:cap(2,'Καλωδίωση / πίνακας / προστασίες',c['cable_length']*c['cable_rate']+c['electric_base']+devices*c['electric_per_device']);labor_e+=c['electric_base_hours']
        if c['electric_hours_override']>=0:labor_e=c['electric_hours_override']
        cap(2,'Εργατικά ηλεκτρολόγου',labor_e*c['electrician'])
    elif c['electrical_mode']=='quote':cap(2,'Ηλεκτρολογική προσφορά',c['electrical_quote'])
    elif labor_e>0:warnings.append('Υφιστάμενα ηλεκτρολογικά: μηδενική νέα χρέωση μόνο εφόσον περιλαμβάνονται όλες οι εργασίες.')
    for s in c['studies']:cap(4,s,c['study_overrides'].get(s,STUDIES[s]*c['study_rate']))
    cap(4,'Αρχικές αναλύσεις',c['initial_basic']*c['lab_basic']+c['initial_full']*c['lab_full']+c['initial_special']);cap(4,'Τέλη / παράβολα',c['permit'])
    op('Τακτικές αναλύσεις',c['routine']*c['lab_basic']+c['special_annual']);event('Εκτεταμένη ανάλυση',c['lab_full'],c['extended_period'],kind='maintenance');op('Λοιπό λειτουργικό κόστος',c['extra_annual'])
    if c['use']=='human':warnings.append('Ανθρώπινη χρήση: μη επιβεβαιωμένη από την εφαρμογή υγειονομική/νομική καταλληλότητα· οικονομικό σενάριο υπό προϋποθέσεις.')
    if h['unmet']>1e-8:warnings.append('Υπάρχει ακάλυπτη ζήτηση χωρίς δίκτυο.')
    if c['tank_mode']=='existing' and c['tank_existing_replacement']==0:warnings.append('Υφιστάμενη κύρια στέρνα: δεν έχει προστεθεί μελλοντική αντικατάσταση χωρίς γνωστό κόστος.')
    if c['use']=='human' and not c['studies']:warnings.append('Δεν επιλέχθηκαν μελέτες ή εκτίμηση κινδύνου. Επιβεβαιώστε εάν περιλαμβάνονται αλλού ή απαιτούνται.')
    vat=1+c['vat']/100;capex=sum(x['cost'] for x in lines)*vat;regular=sum(x['cost'] for x in annual_ops)*vat
    maintenance=sum(x['cost']/x['period'] for x in events if x['kind']=='maintenance')*vat
    opex=regular+maintenance
    def life(N):
        rate=c['discount']/100;flows=[];scheduled=defaultdict(list);parents=defaultdict(list)
        for e in events:
            if not e['parent']:
                t=e['first'];
                while t<N-1e-9:
                    if t>0:parents[e['name']].append(t)
                    t+=e['period']
        for e in events:
            t=e['first'];last=0.
            if e['parent']:
                bounds=sorted(parents[e['parent']])+[N]
                for end in bounds:
                    t=last+e['period']
                    while t<end-1e-9:
                        scheduled[round(t,8)].append(e);t+=e['period']
                    last=end
            else:
                while t<N-1e-9:
                    if t>0:scheduled[round(t,8)].append(e)
                    t+=e['period']
        pv=capex;nom=capex;den=0.;pvop=0.;pvrepl=0.;nomop=0.;nomrepl=0.
        for year in range(1,N+1):
            # use long-run mean year; recurring costs/volumes are real, no inflation.
            factor=(1+rate)**year;den+=h['used']/factor;pvop+=regular/factor;nomop+=regular;flows.append(dict(year=year,opex=regular,volume=h['used'],replacements=0.))
        for t,ee in scheduled.items():
            for x in ee:
                amount=x['cost']*vat
                if x['kind']=='maintenance':
                    nomop+=amount;pvop+=amount/(1+rate)**t;flows[min(N,ceil(t))-1]['opex']+=amount
                else:
                    nomrepl+=amount;pvrepl+=amount/(1+rate)**t;flows[min(N,ceil(t))-1]['replacements']+=amount
        pv+=pvop+pvrepl;nom+=nomop+nomrepl
        # six category costs match numerator
        cats=[sum(x['cost'] for x in lines if x['category']==i)*vat for i in range(5)]+[pvop+pvrepl]
        return dict(years=N,pv=pv,nominal=nom,lcow=pv/den if den>1e-10 else None,pv_volume=den,volume=h['used']*N,opex=nomop,replacements=nomrepl,pv_opex=pvop,pv_replacements=pvrepl,categories=cats,flows=flows,schedule=[dict(time=t,name=x['name'],cost=x['cost']*vat,kind=x['kind']) for t,ee in sorted(scheduled.items()) for x in ee] if details else [])
    result=dict(capacity=v,usable=usable,roof=p.roof,people=p.people,annual=h,capex=capex,opex=opex,regular_opex=regular,maintenance_annual=maintenance,q=q,network_cost=h['mains']*c['network_tariff'],labor_h=labor_h,labor_e=labor_e,buffer=buffer,netq=netq,recovery=rec,pump=pname,warnings=list(dict.fromkeys(warnings)),years={n:life(n) for n in HORIZONS},selected=selected,lines=lines,annual_ops=annual_ops,events=events)
    if not details:result['annual'].pop('records',None)
    return result

def sweep(p,c,mode,series=None,monthly=None,roofs=None,tanks=None,years=50,**changes):
    rows=[]
    for roof in roofs or [p.roof]:
        for tank in tanks or [p.requested]:
            try:
                z=evaluate(replace(p,roof=roof,requested=tank,**changes),c,mode,series,monthly,False);h=z['annual'];a=z['years'][years]
                rows.append(dict(roof=roof,requested=tank,tank=z['capacity'],used=h['used'],coverage=h['coverage'],utilization=h['utilization'],overflow=h['overflow'],mains=h['mains'],unmet=h['unmet'],capex=z['capex'],opex=z['opex'],cost=a['lcow'],total=a['nominal'],pv=a['pv'],buffer=z['buffer'],valid=a['lcow'] is not None,reason='; '.join(z['warnings'])))
            except (ValueError,ZeroDivisionError,OverflowError) as ex:rows.append(dict(roof=roof,requested=tank,tank=tank,valid=False,reason=str(ex),cost=None))
    return rows
