"""Historical data adapters. No automatic substitution of missing records."""
import csv, io, json, math
from datetime import date, datetime, timedelta
from urllib.request import urlopen
from urllib.parse import urlencode

# Representative point coordinates, NOT regional spatial averages.
REGIONS={'Αττική – Μαρκόπουλο':(37.884,23.933),'Εύβοια – Προκόπι':(38.735,23.489),'Βοιωτία – Δαύλεια':(38.514,22.742),'Φωκίδα – Καλοσκοπή':(38.686,22.328),'Κυκλάδες – Νάξος':(37.104,25.376),'Ανατολικό Αιγαίο – Λέσβος (Μυτιλήνη)':(39.107,26.555),'Αθήνα':(37.984,23.728)}
SOURCES={'NASA POWER':'nasa','Open-Meteo ERA5':'era5','Open-Meteo ERA5-Seamless':'era5_seamless','Open-Meteo Best Match':'best_match'}

def value(x,fill=-999):
    try: n=float(x)
    except (ValueError,TypeError):return None
    return n if math.isfinite(n) and n>=0 and n!=fill else None

def decode(payload,source):
    if source=='nasa':
        vals=payload['properties']['parameter']['PRECTOTCORR']; fill=float(payload.get('header',{}).get('fill_value',-999))
        return [(datetime.strptime(d,'%Y%m%d').date(),value(v,fill)) for d,v in vals.items()]
    daily=payload['daily']; dates,vals=daily['time'],daily['precipitation_sum']
    if len(dates)!=len(vals):raise ValueError('Ασυμφωνία ημερομηνιών/τιμών API.')
    return [(date.fromisoformat(d),value(v)) for d,v in zip(dates,vals)]

def fetch(source,lat,lon,start,end):
    if source not in SOURCES.values() or not (-90<=lat<=90 and -180<=lon<=180) or start>end:raise ValueError('Μη έγκυρο αίτημα βροχοπτώσεων.')
    if source=='nasa':
        endpoint='https://power.larc.nasa.gov/api/temporal/daily/point'; params=dict(parameters='PRECTOTCORR',community='AG',latitude=lat,longitude=lon,start=start.strftime('%Y%m%d'),end=end.strftime('%Y%m%d'),format='JSON',**{'time-standard':'UTC'})
    else:
        endpoint='https://archive-api.open-meteo.com/v1/archive'; params=dict(latitude=lat,longitude=lon,start_date=start.isoformat(),end_date=end.isoformat(),daily='precipitation_sum',timezone='UTC',precipitation_unit='mm')
        if source!='best_match':params['models']=source
    with urlopen(endpoint+'?'+urlencode(params),timeout=60) as response:payload=json.load(response)
    return decode(payload,source)

def parse_csv(raw):
    text=raw.decode('utf-8-sig'); sample=text[:4096]
    try: dialect=csv.Sniffer().sniff(sample,delimiters=',;\t')
    except csv.Error: dialect=csv.excel
    rows=[]
    for i,row in enumerate(csv.reader(io.StringIO(text),dialect)):
        if not row or all(not x.strip() for x in row):continue
        if len(row)!=2:raise ValueError('Απαιτούνται ακριβώς δύο στήλες: ημερομηνία και mm.')
        s=row[0].strip(); dt=None
        for f in ('%Y-%m-%d','%d.%m.%Y','%d/%m/%Y'):
            try:dt=datetime.strptime(s,f).date();break
            except ValueError:pass
        if dt is None:
            if i==0 and s.lower() in ('date','ημερομηνία','ημερομηνια'):continue
            raise ValueError(f'Μη έγκυρη ημερομηνία στη γραμμή {i+1}.')
        rows.append((dt,value(row[1].strip().replace(',','.'))))
    if not rows:raise ValueError('Κενό αρχείο.')
    return rows

def validate(rows,start,end,allow_zero=False):
    if start.month!=1 or start.day!=1 or end.month!=12 or end.day!=31 or start>end:raise ValueError('Επιλέξτε πλήρη ημερολογιακά έτη.')
    lookup={}
    for dt,mm in rows:
        if start<=dt<=end:
            if dt in lookup:raise ValueError(f'Διπλή ημερομηνία: {dt}.')
            lookup[dt]=value(mm)
    series=[(start+timedelta(days=i),lookup.get(start+timedelta(days=i))) for i in range((end-start).days+1)]
    counts={}
    for dt,mm in series:
        n,m=counts.get(dt.year,(0,0));counts[dt.year]=(n+1,m+int(mm is None))
    bad=[str(y) for y,(n,m) in counts.items() if m/n>.1 or (m and not allow_zero)]
    if bad:raise ValueError('Ελλιπή έτη: '+', '.join(bad)+'. Επιλέξτε πλήρη συνεχή περίοδο ή επιτρέψτε ρητά μηδενική υποκατάσταση (έως 10% ανά έτος).')
    return series
