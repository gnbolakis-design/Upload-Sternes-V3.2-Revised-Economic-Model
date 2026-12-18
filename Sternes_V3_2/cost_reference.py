"""Indicative final-consumer EUR reference curves, December 2026.
Reference points are estimates derived from market and literature, not supplier quotes.
Interpolation is linear; extrapolation uses final segment and requires confirmation.
"""
from math import ceil
HORIZONS=(25,50)
TANK_TYPES={'plastic_above':'Υπέργεια πλαστική (PE)','plastic_below':'Υπόγεια πλαστική (PE)','concrete_precast':'Προκατασκευασμένη σκυροδέματος','concrete_cast':'Επί τόπου σκυρόδεμα (εκτίμηση)'}
CURVES={
'plastic_above':[(1,300),(2,530),(2.5,657.2),(3,731.6),(5,756.4),(8,1178),(10,1351.6),(20,2535.8),(25,3131),(30,4371)],
'plastic_below':[(1,650),(2,950),(3,1250),(5,2050),(7,2200),(10,3000),(15,4100),(20,5200),(25,6300)],
'concrete_precast':[(3,900),(5,1100),(10,1600),(15,2300),(20,3000),(25,3700)],
'concrete_cast':[(3,1700),(5,2200),(10,3200),(15,4200),(20,5200),(25,6200)],
}
POTABLE_BELOW=[(2,1180),(3,1450),(5,2296),(7.5,2971),(10,3500)]
# Standard access / ground, ordinary placement and local delivery together, no pipes or trades.
INSTALL={'plastic_above':(200,16),'plastic_below':(400,60),'concrete_precast':(400,60),'concrete_cast':(400,60)}
LIFE={'plastic_above':30,'plastic_below':30,'concrete_precast':50,'concrete_cast':50}

def tank_points(kind,use):
    if kind=='plastic_below' and use=='human':return list(POTABLE_BELOW)
    rows=CURVES[kind]
    # Potable-grade materials/finish are a provisional budget allowance, not certification.
    return [(v,round(p*1.10,2) if use=='human' else p) for v,p in rows]

def interpolate(v,rows):
    if v<=rows[0][0]:return rows[0][1]
    for (a,x),(b,y) in zip(rows,rows[1:]):
        if v<=b:return x+(v-a)*(y-x)/(b-a)
    (a,x),(b,y)=rows[-2:];return y+(v-b)*(y-x)/(b-a)

def tank_price(v,kind,use):
    return interpolate(v,tank_points(kind,use))

def tank_reference_size(v,kind,use):
    rows=tank_points(kind,use)
    # Snap to listed reference sizes; extrapolated values are a single custom tank estimate,
    # not proof of available commercial model.
    return next((a for a,_ in rows if a>=v-1e-8),ceil(v))

def installation(v,kind,base=-1,rate=-1):
    b,r=INSTALL[kind];return (b if base<0 else base)+(r if rate<0 else rate)*v

PROBLEMS={
'Θολότητα / αιωρούμενα στερεά':'turbidity',
'Μικροβιολογική επιβάρυνση':'uv',
'Οσμή / γεύση / οργανικές ενώσεις':'carbon',
'Σίδηρος / μαγγάνιο':'iron',
'Χαμηλό pH':'ph',
'Νιτρικά':'nitrate',
'Αρσενικό':'arsenic',
'PFAS':'pfas',
'Αυξημένη αγωγιμότητα / άλατα':'ro',
}
# No generic central domestic quote is verified for these specific contaminants;
# an actual rated system and manual price are required to calculate if selected.
QUOTE_ONLY={'nitrate','arsenic','pfas','ro','chlorine','integrated','ph','quality'}
