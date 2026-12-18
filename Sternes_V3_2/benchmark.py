"""External check: Spain 2011. No fitting of default cost parameters to results.
Published component prices reproduced in Khan 2016, tables 3.2 and 3.3.
No original daily series / equipment model numbers / tank material in retrieved tables.
"""
from engine import *
import csv
REF={5:2872,10:4466,15:6554,20:7714,30:10150}
SOURCE='https://www.iit.comillas.edu/documentacion/workingpaper/IIT-16-107A/Parameterizing_the_water_system_for_the_SPATNEX-WE_%28Spatial_and_Temporal_Nexus_-Water_Energy%29_model._Case_study_for_Spain.pdf'
def check():
    rows=[];detail=[]
    for v in (5,10):
        for kind in ('plastic_below','concrete_precast'):
            # Same published uses, roof, demand, residents, runoff. No evidence of
            # first flush, laboratory analyses or separate treatment beyond one filter.
            # Unspecified tank material, piping layout, pressure, refill, weather pattern:
            # use default reference assumptions; no extra network refill hardware, no network water.
            c=config();c.update(use='other',uses=['WC','Πλύσιμο ρούχων (εφόσον επιτρέπεται)'],tank_type=kind,
                basic_mode='collection_only',first_flush_mode='none',leaf_enabled=False,initial_basic=0,initial_full=0,
                routine=0.,extended_period=0.,quality_problems=[],addons=[],sensors=[])
            p=Inputs(roof=107,people=3,daily=43,requested=v,runoff=.85,rain=612.5,dry=60,interval=5)
            r=evaluate(p,c,3);reference=REF[v]+700+750+300+400
            # Compare bundled equipment and installation together, no invented split of published labor.
            lines=r['lines'];take=lambda cond:sum(x['cost'] for x in lines if cond(x))
            tank=take(lambda x:x['name']=='Κύρια δεξαμενή')
            install=take(lambda x:x['category']==1 and x['name']!='Κύρια δεξαμενή')
            pump=take(lambda x:x['name'].startswith('Κύρια αντλία'))
            filt=take(lambda x:x['category']==3 and not x['name'].startswith('Κύρια αντλία'))
            trade=take(lambda x:x['category']==2)
            en=sum(x['cost'] for x in r['annual_ops'] if 'ρεύμα' in x['name'])
            maint=r['opex']-en
            rows.append(dict(tank_m3=v,assumed_type=kind,reference_capex_2011=reference,model_capex_2026=round(r['capex'],2),capex_difference_pct=round(100*(r['capex']/reference-1),2),
                reference_maintenance_eur_year=50,model_maintenance_eur_year=round(maint,2),maintenance_difference_pct=round(100*(maint/50-1),2),
                model_electricity_eur_year=round(en,2),model_total_opex_eur_year=round(r['opex'],2),
                reference_total_opex_eur_year='not reported',rainfall='synthetic assumption 612.5 mm; no historical series',model_rain_used_m3_year=round(r['annual']['used'],2)))
            for name,old,new in [('tank',REF[v],tank),('installation',700,install),('pump hardware',750,pump),('filter hardware',400,filt),('pipes + all trade labor/electrics',300,trade)]:
                detail.append(dict(tank_m3=v,assumed_type=kind,category=name,reference_eur_2011=old,model_eur_2026=round(new,2),scope='Only total CAPEX comparable; published labor allocation unknown'))
    for filename,rr in [('benchmark_spain.csv',rows),('benchmark_spain_breakdown.csv',detail)]:
        with open(filename,'w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=rr[0].keys());w.writeheader();w.writerows(rr)
    return rows
if __name__=='__main__':
    for row in check():print(row)
