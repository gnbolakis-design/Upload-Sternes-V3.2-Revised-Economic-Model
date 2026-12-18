import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import date
from dataclasses import replace
from copy import deepcopy
from pathlib import Path
from engine import *
from rain_data import REGIONS,SOURCES,fetch,parse_csv,validate
from hydro_v2 import dry_stats
st.set_page_config(page_title='Ιδιωτικές στέρνες | V3.2',layout='wide')
st.title('Ιδιωτικές στέρνες — V3.2')
st.caption('Εργαλείο οικονομικής προμελέτης κατοικιών • 25 / 50 έτη • Ενεργή μέθοδος 1 ή 2 • Δεν αποτελεί έγκριση εγκατάστασης')
method=st.radio('Ενεργή υδρολογική μέθοδος',['1 — Χειροκίνητη','2 — Γεωγραφική / ιστορική'],horizontal=True)
manual=method.startswith('1'); tabs=st.tabs(['1. Χειροκίνητη','2. Γεωγραφική','3. Κοστολόγηση','4. Οικονομικά 1','5. Οικονομικά 2','6. Διαγράμματα 1','7. Διαγράμματα 2'])
if 'v3_config' not in st.session_state:st.session_state.v3_config=config()
c=deepcopy(st.session_state.v3_config)
if st.sidebar.button('Επαναφορά όλων των παραμέτρων'):
    for key in list(st.session_state.keys()):del st.session_state[key]
    st.rerun()
st.sidebar.caption('Οι τιμές καταλόγου έχουν καταγραφεί στην προηγούμενη μελέτη. Όσα στοιχεία λείπουν εμφανίζονται ως εκτιμήσεις / προϋποθέσεις. Το μοντέλο δεν εγγυάται υγειονομική καταλληλότητα.')
def num(label,key,default,minv=0.,maxv=None,step=None,help=None):
    if isinstance(default,int) and float(minv).is_integer() and (maxv is None or float(maxv).is_integer()) and (step is None or float(step).is_integer()):return st.number_input(label,min_value=int(minv),max_value=int(maxv) if maxv is not None else None,value=int(default),step=int(step or 1),key=key,help=help)
    return st.number_input(label,min_value=float(minv),max_value=float(maxv) if maxv is not None else None,value=float(default),step=float(step or .1),key=key,help=help,format='%.3f' if abs(default)<1 else '%.2f')
def inp(k,label,minv=0.,maxv=None,step=None):
    c[k]=num(label,'c_'+k,c[k],minv,maxv,step);return c[k]
def select(k,label,choices,labels=None):
    c[k]=st.selectbox(label,choices,index=choices.index(c[k]) if c[k] in choices else 0,format_func=(lambda x:labels.get(x,x)) if labels else str,key='c_'+k);return c[k]
def check(k,label):c[k]=st.checkbox(label,value=c[k],key='c_'+k);return c[k]
def euro(x):return '—' if x is None else f'{x:,.2f} €'
def fmt(x):return '—' if x is None else f'{x:,.2f}'
def active_notice():st.info('Η καρτέλα είναι ανενεργή. Επιλέξτε την αντίστοιχη μέθοδο στην κορυφή.')
def hinputs(prefix,historical=False):
    cols=st.columns(3)
    with cols[0]:roof=num('Επιφάνεια συλλογής (m²)',prefix+'roof',100.,1.,3000.);people=num('Κάτοικοι',prefix+'people',4,1,100);daily=num('Κατανάλωση (L/κάτοικο/ημέρα)',prefix+'daily',150.,0.,1000.)
    with cols[1]:requested=num('Ζητούμενη ωφέλιμη χωρητικότητα (m³)',prefix+'tank',12.,.1,1000.);runoff=num('Συντελεστής απορροής',prefix+'runoff',.8,0.,1.,.05);eff=num('Λοιπή αποδοτικότητα στέγης (όχι φίλτρο/First Flush)',prefix+'eff',1.,0.,1.,.05)
    with cols[2]:mode=st.radio('Στρατηγική αναπλήρωσης',[1,2,3],format_func=lambda x:{1:'Μόνο έλλειμμα',2:'Πλήρης στο τέλος ημέρας',3:'Χωρίς δίκτυο'}[x],key=prefix+'mode')
    rain,dry,interval=600.,180,7
    if not historical:
        a,b,d=st.columns(3)
        with a:rain=num('Ετήσια βροχόπτωση (mm)',prefix+'rain',600.,0.,4000.)
        with b:dry=num('Συνεχόμενη ανομβρία (ημέρες)',prefix+'dry',180,0,365)
        with d:interval=num('Βροχή κάθε πόσες ημέρες (εκτός ανομβρίας)',prefix+'interval',7,1,365)
        st.caption('Συνθετικό έτος, με την ετήσια βροχόπτωση κατανεμημένη σε επεισόδια έξω από την ανομβρία.')
    monthly=None
    if st.checkbox('Μηνιαία μεταβολή ζήτησης',key=prefix+'monthly_on'):
        monthly=[]
        for start in range(0,12,4):
            cc=st.columns(4)
            for i,col in enumerate(cc,start):
                with col:monthly.append(num(f'Μήνας {i+1} (L/κάτοικο/ημ.)',prefix+f'm{i}',daily,0.,1000.))
    return Inputs(rain=rain,dry=dry,roof=roof,requested=requested,people=people,daily=daily,runoff=runoff,efficiency=eff,interval=interval),mode,monthly
p=None;series=None;monthly=None;mode=1
with tabs[0]:
    st.header('1. Χειροκίνητη διαστασιολόγηση')
    if manual:p,mode,monthly=hinputs('m_')
    else:active_notice()
with tabs[1]:
    st.header('2. Γεωγραφική διαστασιολόγηση – ιστορικές ημερήσιες βροχές')
    if not manual:
        p,mode,monthly=hinputs('g_',True)
        src=st.radio('Πηγή βροχής',['CSV','API','Δοκιμαστικό CSV'],horizontal=True)
        if src=='CSV':
            uploaded=st.file_uploader('CSV ημερομηνία, mm — πλήρη ημερολογιακά έτη',type='csv')
            if uploaded:
                try:
                    rr=parse_csv(uploaded.getvalue());start=date(min(x[0] for x in rr).year,1,1);end=date(max(x[0] for x in rr).year,12,31);allow=st.checkbox('Ρητή υποκατάσταση ελλείψεων με 0 (έως 10%)');series=validate(rr,start,end,allow)
                except Exception as e:st.error(str(e))
        elif src=='Δοκιμαστικό CSV':
            rr=parse_csv(Path(__file__).with_name('example_rainfall.csv').read_bytes());series=validate(rr,date(rr[0][0].year,1,1),date(rr[-1][0].year,12,31));st.warning('Συνθετικό αρχείο δοκιμής, όχι πραγματική τοποθεσία.')
        else:
            region=st.selectbox('Ενδεικτική θέση',list(REGIONS));a,b,d,e=st.columns(4)
            with a:lat=num('Γεωγραφικό πλάτος','lat_'+region,REGIONS[region][0],-90.,90.)
            with b:lon=num('Γεωγραφικό μήκος','lon_'+region,REGIONS[region][1],-180.,180.)
            with d:sy=num('Αρχικό έτος','sy',2015,1981,2025)
            with e:ey=num('Τελικό έτος','ey',2024,sy,2025)
            provider=st.selectbox('Πάροχος',list(SOURCES));key=(provider,lat,lon,sy,ey)
            if st.button('Λήψη ιστορικών δεδομένων'):
                try:
                    with st.spinner('Λήψη ημερήσιων δεδομένων'):st.session_state['series_api']=(key,validate(fetch(SOURCES[provider],lat,lon,date(sy,1,1),date(ey,12,31)),date(sy,1,1),date(ey,12,31)))
                except Exception as ex:st.error(str(ex))
            if st.session_state.get('series_api',(None,None))[0]==key:series=st.session_state.series_api[1]
        if series:
            longest,mean=dry_stats(series);st.success(f'{len(series):,} ημέρες • μέση ετήσια βροχή {sum(mm or 0 for _,mm in series)/len(set(dt.year for dt,_ in series)):.1f} mm • μέγιστη ανομβρία {longest} ημέρες (<1 mm/ημ.)')
        else:st.info('Φορτώστε χρονοσειρά για να ενεργοποιηθούν τα οικονομικά αποτελέσματα.')
    else:active_notice()
with tabs[2]:
    st.header('3. Κοινή τεχνική και οικονομική παραμετροποίηση')
    st.caption('Μία ενεργή υδρολογική μέθοδος. Όλες οι τιμές αλλάζουν εδώ, οι παράμετροι του σεναρίου στις Καρτέλες 1/2.')
    use=select('use','Χρήση νερού',['human','other'],{'human':'Ανθρώπινη κατανάλωση','other':'Μη ανθρώπινη κατανάλωση'})
    if st.session_state.get('last_use',use)!=use:
        for k,v in {'initial_full':0,'routine':1. if use=='human' else 0.,'extended_period':0.,'first_flush_mode':'auto' if use=='human' else 'none'}.items():c[k]=v;st.session_state['c_'+k]=v
    st.session_state['last_use']=use
    if use=='other':c['uses']=st.multiselect('Προβλεπόμενες χρήσεις',['Άρδευση','WC','Εξωτερικός καθαρισμός','Πλύσιμο ρούχων (εφόσον επιτρέπεται)'],default=c['uses'],key='uses')
    check('approval','Έχουν ελεγχθεί η νομιμότητα, η ποιότητα νερού και η τεχνική καταλληλότητα (δήλωση χρήστη)')
    with st.expander('1. Στέγη και επιφάνεια συλλογής',expanded=False):
        select('roof_mode','Κατάσταση στέγης',['existing','new','quote'],{'existing':'Υφιστάμενη κατάλληλη','new':'Νέα διαμόρφωση','quote':'Ολοκληρωμένη προσφορά'})
        if c['roof_mode']=='new':
            prods={'AQUAMAT-FLEX':15.,'ST':12.4,'Hyperdesmo':22.32,'Mapelastic':24.8,'TECNOCOAT P2049':56.,'Άλλο':c['roof_unit']};prod=select('roof_product','Υλικό',list(prods));inp('roof_unit','Τιμή εφαρμογής €/m² (υλικά + εργασία)',0.);st.caption(f'Τιμή αναφοράς {prod}: {prods[prod]:.2f} €/m². Ελέγξτε την καταλληλότητα στέγης.');
            st.button('Χρήση τιμής αναφοράς υλικού',on_click=lambda:st.session_state.update(c_roof_unit=prods[prod]))
        if c['roof_mode']=='quote':inp('roof_quote','Συνολικό κόστος προσφοράς €')
        inp('roof_factor','Συντελεστής πραγματικής επιφάνειας',1.,3.);inp('roof_fraction','Κλάσμα επεξεργαζόμενης στέγης',0.,1.);inp('roof_clean','Καθαρισμός €/m² (0 για ασφαλή ίδια εργασία)');inp('roof_clean_freq','Καθαρισμοί ανά έτος');check('roof_renew','Ανανέωση επίστρωσης');inp('roof_life','Διάρκεια επίστρωσης (έτη)',1)
    with st.expander('2. Στέρνα και χωματουργικά'):
        select('tank_mode','Κατάσταση στέρνας',['new','existing','quote'],{'new':'Νέα – αυτόματη επιλογή','existing':'Διαθέτω ήδη στέρνα','quote':'Δική μου προσφορά'})
        select('tank_type','Τύπος δεξαμενής',list(TANK_TYPES),TANK_TYPES)
        st.write(f'Απαιτούμενη χωρητικότητα: {p.requested if p else 0:g} m³ (από 1 ή 2)')
        if c['tank_mode']=='existing':inp('tank_existing_op','Λοιπό ετήσιο OPEX στέρνας (€)');inp('tank_existing_replacement','Μελλοντικό κόστος αντικατάστασης (€)');inp('tank_remaining','Υπολειπόμενη διάρκεια ζωής (έτη)',.1)
        if c['tank_mode']=='quote':inp('tank_custom','Ονομαστική χωρητικότητα προσφοράς (m³, 0=ζητούμενη)');inp('tank_quote','Τιμή αγοράς (€)')
        inp('tank_usable','Ωφέλιμο κλάσμα χωρητικότητας',.1,1.)
        if c['tank_mode']=='new':
            v=tank_reference_size(p.requested/c['tank_usable'],c['tank_type'],use)
            st.caption(f'Ενδεικτική αγορά {v:g} m³: {euro(tank_price(v,c["tank_type"],use))}. Τιμή αναφοράς, όχι προσφορά.')
            inp('tank_price_override','Δική μου συνολική τιμή αγοράς (€), -1=αναφορά',-1.)
        with st.popover('Διάρκεια ζωής και συντήρηση δεξαμενής'):
            inp('tank_life',f'Διάρκεια ζωής (0=αναφορά {LIFE[c["tank_type"]]} έτη)',0);check('tank_initial_clean','Αρχικός καθαρισμός απαιτείται');inp('tank_clean_period','Περιοδικός καθαρισμός ανά έτη (0=χωρίς προγραμματισμένο)');inp('tank_clean_override','Τιμή καθαρισμού (€), -1=αυτόματο',-1.)
        if c['tank_mode']!='existing':
            inp('delivery','Επιπλέον μεταφορικά πέραν τυπικής εγκατάστασης (€)');select('earth_mode','Χωματουργικά / βάση / τοποθέτηση',['auto','quote','none'],{'auto':'Τιμή αναφοράς ανά μέγεθος','quote':'Συνολική προσφορά','none':'Περιλαμβάνονται / δεν απαιτούνται'})
            if c['earth_mode']=='quote':inp('earth_quote','Συνολική προσφορά εγκατάστασης (€)')
            if c['earth_mode']=='auto':
                v=select_tank(p,c)[0] if c['tank_mode']=='new' else c['tank_custom'] or p.requested/c['tank_usable']
                st.caption(f'Αυτόματη εκτίμηση τυπικής εγκατάστασης: {euro(installation(v,c["tank_type"],c["install_base"],c["install_rate"]))} (χωρίς υδραυλικά/ηλεκτρολογικά)')
                with st.popover('Επεξεργασία συνάρτησης κόστους εγκατάστασης'):
                    b,r=INSTALL[c['tank_type']]
                    inp('install_base',f'Σταθερό κόστος €, -1=αναφορά {b:g}',-1.)
                    inp('install_rate',f'Μεταβλητό κόστος €/m³, -1=αναφορά {r:g}',-1.)
    with st.expander('3. Υδραυλικές και ηλεκτρολογικές εγκαταστάσεις'):
        select('pipe_mode','Υδραυλικά',['auto','existing','quote'],{'auto':'Αυτόματα','existing':'Υπάρχουν σωληνώσεις','quote':'Προσφορά όλων των υδραυλικών εργασιών'})
        if c['pipe_mode']=='quote':inp('pipe_quote','Συνολική προσφορά υδραυλικών (€)')
        inp('plumber','Ωριαία χρέωση υδραυλικού (€)');inp('plumbing_hours_override','Συνολικές εργατοώρες υδραυλικού, -1=αυτόματα',-1.)
        if c['pipe_mode']=='auto':
            check('existing_gutters','Υφιστάμενες κατάλληλες υδρορροές')
            check('existing_inlet','Υφιστάμενος αγωγός προς δεξαμενή')
            check('existing_distribution','Υφιστάμενο κατάλληλο δίκτυο χρήσεων')
            check('existing_overflow','Υφιστάμενος αγωγός υπερχείλισης')
            with st.popover('Μήκη, τιμές και εργατικά σωληνώσεων'):
                st.caption('Κατοικία αναφοράς 100 m², δίρριχτη, 3 m/όροφο: 20 + 6 + 15 + 20 + 5 = 66 m. Χρεώνονται μόνο νέα τμήματα.')
                select('roof_shape','Σχήμα στέγης',['gable','hip','flat'],{'gable':'Δίρριχτη','hip':'Τετράρριχτη','flat':'Επίπεδη'});inp('floors','Όροφοι',1)
                for i,label in enumerate(['Οριζόντιες υδρορροές','Κατακόρυφες υδρορροές','Αγωγός προς στέρνα','Δίκτυο χρήσεων','Υπερχείλιση']):
                    a,b=st.columns(2)
                    with a:c['pipe_lengths'][i]=num(label+' m (-1=αυτόματα μόνο για υδρορροές)','len'+str(i),c['pipe_lengths'][i],-1. if i<2 else 0.)
                    with b:c['pipe_rates'][i]=num(label+' €/m','rate'+str(i),c['pipe_rates'][i])
                inp('fittings','Προσαύξηση εξαρτημάτων (κλάσμα)',0.,1.);inp('productivity','Παραγωγικότητα m/ώρα',.1);inp('connect_hours','Ώρες συνδέσεων / δοκιμής')
        select('electrical_mode','Ηλεκτρολογικά',['auto','existing','quote'],{'auto':'Αυτόματα','existing':'Πλήρως υφιστάμενη κατάλληλη εγκατάσταση','quote':'Προσφορά υλικών και εργατικών'})
        inp('electrician','Ωριαία χρέωση ηλεκτρολόγου (€)')
        if c['electrical_mode']=='quote':inp('electrical_quote','Συνολική προσφορά ηλεκτρολογικών (€)')
        else:
            inp('electric_hours_override','Συνολικές ώρες ηλεκτρολόγου, -1=αυτόματα',-1.)
            with st.popover('Ηλεκτρολογικά υλικά – εκτιμήσεις προμελέτης'):
                for k,l in [('cable_length','Καλώδιο m'),('cable_rate','Καλώδιο €/m'),('electric_base','Πίνακας/προστασίες €'),('electric_per_device','Πρόσθετα υλικά ανά ηλεκτρική συσκευή €'),('electric_base_hours','Βασικές ώρες καλωδίωσης/προστασιών')]:inp(k,l)
    with st.expander('4. Εξοπλισμός και συστήματα επεξεργασίας',expanded=True):
        st.subheader('4.1. Συλλογή και προφίλτρα');check('collection_existing','Διαθέτω ήδη κατάλληλο εξοπλισμό συλλογής');
        if c['collection_existing']:inp('collection_op','Ετήσιο OPEX συλλογής (€)');inp('collection_replacement','Μελλοντικό κόστος αντικατάστασης (€)');inp('collection_remaining','Υπολειπόμενη ζωή συλλογής (έτη)',.1)
        inp('downpipes','Αριθμός κατακόρυφων κλάδων συλλογής',1)
        check('leaf_enabled','Πρόσθετες φυλλοπαγίδες (εφόσον δεν καλύπτονται από το προφίλτρο)')
        select('first_flush_mode','First Flush',['auto','existing','none'],{'auto':'Αυτόματα','existing':'Υφιστάμενο','none':'Δεν χρησιμοποιείται (τεχνική αξιολόγηση)'});inp('first_flush','Εκτροπή L/m² ανά επεισόδιο');inp('filter_eff','Ανάκτηση προφίλτρου',0.,1.)
        with st.popover('Τιμές συλλογής'):
            inp('filter_price_override','Δική μου τιμή προφίλτρου (€), -1=αναφορά',-1.)
            for k,l in [('first_flush_price20','First Flush 20 L (€)'),('first_flush_price40','First Flush 40 L (€)'),('leaf_price','Φυλλοπαγίδα (€)')]:inp(k,l)
        st.subheader('4.2. Αντλίες');select('pump_mode','Αντλία',['auto','existing','quote','gravity'],{'auto':'Οικονομικότερη κατάλληλη','existing':'Υφιστάμενη','quote':'Δική μου λύση','gravity':'Βαρύτητα'});select('q_mode','Παροχή κατοικίας',['auto','manual'],{'auto':'Ενδεικτική βάσει κατοίκων','manual':'Ορίζω απαιτούμενη παροχή'});
        if c['q_mode']=='manual':inp('q','Απαιτούμενη παροχή m³/h',.1,30.)
        st.caption(f'Παροχή προμελέτης: {demand_flow(p,c):g} m³/h. Ελέγξτε την ταυτόχρονη ζήτηση.')
        if c['pump_mode'] in ('existing','quote'):inp('pump_quote','Κόστος αγοράς / μελλοντικής αντικατάστασης αντλίας (€)')
        if c['pump_mode']=='existing':inp('pump_op','Ετήσιο λειτουργικό κόστος αντλίας (€)');inp('pump_remaining','Υπολειπόμενη διάρκεια ζωής (έτη)',.1)
        with st.popover('Πίεση, ενέργεια, συντήρηση αντλίας'):
            inp('pump_sec','Μετρημένη κατανάλωση kWh/m³, -1=υδραυλικός υπολογισμός',-1.)
            inp('pump_install_h','Ώρες υδραυλικού ανά αντλία');inp('pump_install_e','Ώρες ηλεκτρολόγου ανά αντλία')
            for k,l in [('pressure','Απαιτούμενη πίεση bar'),('height','Υψομετρική διαφορά m'),('loss_head','Λοιπές απώλειες m'),('margin_head','Περιθώριο μανομετρικού (κλάσμα)'),('pump_eff','Απόδοση αντλίας'),('pump_standby','Ισχύς αναμονής W'),('pump_life','Διάρκεια ζωής έτη'),('pump_service','Κόστος συντήρησης €'),('pump_service_period','Συντήρηση ανά έτη'),('wash_head','Μανομετρικό πλύσης φίλτρων (m, παραδοχή)')]:inp(k,l,.01 if k=='pump_eff' else 0.,1. if k in ['pump_eff','margin_head'] else None)
        st.subheader('4.3. Basic Plan');select('basic_mode','Βασικό σύστημα',['auto','existing']+(['collection_only'] if use=='other' else []),{'auto':'Αυτόματα','existing':'Διαθέτω ήδη κατάλληλο σύστημα','collection_only':'Μόνο κατάλληλο προφίλτρο συλλογής'});
        if c['basic_mode']=='existing':inp('basic_op','Ετήσιο OPEX του Basic Plan (€)');inp('basic_replacement','Κόστος αντικατάστασης (€)');inp('basic_remaining','Υπολειπόμενη ζωή (έτη)',.1)
        else:st.caption('Ανθρώπινη: μηχανική διήθηση + UV, μόνο με κατάλληλη ποιότητα. Άρδευση: κατάλληλο προφίλτρο συλλογής. Λοιπές χρήσεις: βασική διήθηση ανά αξιολόγηση.')
        st.subheader('4.4. Advanced Add-ons')
        c['quality_problems']=st.multiselect('Προβλήματα ποιότητας νερού (βάσει αναλύσεων)',list(PROBLEMS),default=c['quality_problems'],key='quality_problems')
        if c['quality_problems']:st.caption('Προτεινόμενες διεργασίες προς επιβεβαίωση: '+', '.join(LABELS[PROBLEMS[g]] for g in c['quality_problems']))
        st.caption('Για ειδικούς ρύπους απαιτείται πραγματική οικιακή μονάδα πλήρους παροχής και τεκμηριωμένη προσφορά, όχι θεωρητική βιομηχανική λύση.')
        c['addons']=st.multiselect('Απαιτούμενες πρόσθετες τεχνολογίες',ADDONS,default=c['addons'],format_func=lambda x:LABELS[x],key='addons')
        if 'integrated' in c['addons']:c['integrated_covers']=st.multiselect('Ποιες διεργασίες αντικαθιστά η ολοκληρωμένη μονάδα;', [x for x in ADDONS if x!='integrated'],default=c['integrated_covers'],format_func=lambda x:LABELS[x],key='covers')
        st.subheader('4.5. Αναπλήρωση');st.write('Χωρίς αναπλήρωση' if mode==3 else 'Αυτόματη διάταξη αναπλήρωσης από την ενεργή στρατηγική');
        if mode!=3:inp('refill_hours','Διαθέσιμες ώρες αναπλήρωσης',.1,24.);inp('mains_available','Διαθέσιμη παροχή δικτύου m³/h',.01)
        st.subheader('4.6. Δεύτερη δεξαμενή');st.caption('Αυτόματη ενεργοποίηση αν η καθαρή παραγωγή υπολείπεται της στιγμιαίας ζήτησης.');select('buffer_mode','Διάταξη',['auto','existing','quote','none'],{'auto':'Αυτόματα αν απαιτείται','existing':'Υφιστάμενη δεξαμενή','quote':'Δική μου προσφορά δεξαμενής','none':'Δεν επιθυμώ δεύτερη δεξαμενή'})
        if c['buffer_mode']!='none':select('buffer_type','Τύπος δεύτερης δεξαμενής',['plastic_above','plastic_below','concrete_precast'],TANK_TYPES)
        if c['buffer_mode'] in ('existing','quote'):inp('buffer_custom','Διαθέσιμη ονομαστική χωρητικότητα δεύτερης δεξαμενής (L)')
        if c['buffer_mode']=='quote':inp('buffer_quote','Τιμή δεύτερης δεξαμενής €')
        if c['buffer_mode']=='existing':inp('buffer_op','Ετήσιο OPEX δεύτερης δεξαμενής €');inp('buffer_remaining','Υπολειπόμενη ζωή έτη',.1);inp('buffer_replacement','Κόστος αντικατάστασης €')
        select('buffer_pump_mode','Πρόσθετη αντλία (μόνο εφόσον απαιτείται)',['auto','existing','quote'],{'auto':'Αυτόματα','existing':'Υφιστάμενη κατάλληλη αντλία','quote':'Προσφορά'})
        if c['buffer_pump_mode']!='auto':inp('buffer_pump_price','Κόστος πρόσθετης αντλίας / αντικατάστασης €')
        if c['buffer_pump_mode']=='existing':inp('buffer_pump_op','Ετήσιο OPEX πρόσθετης αντλίας €');inp('buffer_pump_remaining','Υπολειπόμενη ζωή πρόσθετης αντλίας έτη',.1)
        with st.popover('Παράμετροι δεύτερης δεξαμενής'):
            inp('buffer_install_override','Συνολική εγκατάσταση δεύτερης δεξαμενής (€), -1=αναφορά',-1.)
            inp('buffer_pipe_length','Πρόσθετες σωληνώσεις m');inp('buffer_pipe_rate','Πρόσθετες σωληνώσεις €/m');inp('buffer_clean_period','Καθαρισμός δεύτερης δεξαμενής ανά έτη (0=καμία)');inp('buffer_clean_override','Καθαρισμός δεύτερης δεξαμενής €, -1=αναφορά',-1.)
            inp('buffer_peak_count','Συνεχόμενες ισοδύναμες αιχμές χωρίς ανάκτηση',1,10)
            inp('peak_min','Διάρκεια αιχμής λεπτά',1.,120.);inp('production_hours','Διαθέσιμες ώρες παραγωγής',.1,24.);inp('buffer_usable','Ωφέλιμο κλάσμα δεύτερης δεξαμενής',.1,1.);inp('buffer_price_l','Εκτίμηση €/L');inp('buffer_min_price','Ελάχιστο κόστος δεξαμενής €');inp('buffer_life','Διάρκεια ζωής έτη',1);inp('buffer_h','Ώρες υδραυλικού δεξαμενής');inp('buffer_e','Ώρες ηλεκτρολόγου δεξαμενής')
        st.subheader('4.7. Αισθητήρες, αυτοματισμοί, τηλεμετρία');c['sensors']=st.multiselect('Πρόσθετες λειτουργίες',SENSORS,default=c['sensors'],format_func=lambda x:LABELS[x],key='sensors')
        # Per active group: auto pick, existing, quote and model overrides. Other records retained in catalog.
        groups=list(dict.fromkeys(treatment_groups(c)+c['sensors']+(['refill'] if mode!=3 else [])+(['plc'] if mode==2 else [])))
        if 'gateway' in groups and 'logger' not in groups:groups.append('logger')
        with st.popover('Αναλυτικές παράμετροι επιλεγμένων τεχνολογιών (όλες επεξεργάσιμες)'):
            for g in groups:
                st.markdown('**'+LABELS[g]+'**');o=c['overrides'].get(g,{})
                try:ref=choice(g,demand_flow(p,c) if g in ADDONS else 0,{**c,'overrides':{}})
                except (ValueError,TypeError,KeyError) as ex:st.warning(str(ex));continue
                st.caption(f"Αναφορά: {ref['name']} — {ref['price']:.2f} € | {ref['source']}")
                if g in QUOTE_ONLY:st.warning('Η παλαιότερη ενδεικτική εγγραφή δεν αποτελεί επιβεβαιωμένη οικιακή λύση. Συμπληρώστε πραγματική προσφορά ή υπάρχον σύστημα.')
                mm=st.radio('Τρόπος',['auto','existing','quote'],index=['auto','existing','quote'].index(o.get('mode','auto')),format_func=lambda x:{'auto':'Αυτόματα','existing':'Διαθέτω ήδη','quote':'Δική μου λύση/προσφορά'}[x],key='mode_'+g,horizontal=True);o['mode']=mm
                if mm!='auto':
                    if mm=='quote':o['price']=num('Τιμή αγοράς €','quote_'+g,float(o.get('price',ref['price'])))
                    o['annual_override']=num('Ετήσιο λειτουργικό κόστος €','op_'+g,float(o.get('annual_override') or 0.));o['replacement']=num('Κόστος μελλοντικής αντικατάστασης €','rep_'+g,float(o.get('replacement',ref['price'])));o['remaining']=num('Υπολειπόμενη/αρχική διάρκεια ζωής έτη','rem_'+g,float(o.get('remaining',ref['life'])),.1);o['q']=num('Δηλωμένη παροχή μονάδας m³/h','rated_'+g,float(o.get('q',ref['q'])),.01)
                    o['life']=num('Διάρκεια ζωής (έτη)','life_'+g,float(o.get('life',ref['life'])),.1);o['recovery']=num('Ανάκτηση (κλάσμα)','rec_'+g,float(o.get('recovery',ref['recovery'])),.01,1.);o['h']=num('Ώρες υδραυλικού εγκατάστασης','h_'+g,float(o.get('h',1.)));o['e']=num('Ώρες ηλεκτρολόγου εγκατάστασης','e_'+g,float(o.get('e',ref['e'])));o['head']=num('Πτώση πίεσης (m)','head_'+g,float(o.get('head',ref['head'])));o['wash']=num('Νερό ανά πλύση (m³)','wash_'+g,float(o.get('wash',ref['wash'])));o['washes']=num('Πλύσεις/έτος','washes_'+g,float(o.get('washes',ref['washes'])))
                else:
                    if st.checkbox('Χειροκίνητη τροποποίηση τιμών και τεχνικών παραμέτρων',value=bool(o.get('edited',False)),key='edit_'+g):
                        if not o.get('edited',False):o={'mode':'auto','edited':True}
                        o['edited']=True
                        for k,l in [('price','Τιμή αγοράς €'),('q','Παροχή m³/h'),('life','Διάρκεια ζωής έτη'),('h','Εργατοώρες υδραυλικού'),('e','Εργατοώρες ηλεκτρολόγου'),('power','Ισχύς W'),('standby','Ισχύς αναμονής W'),('parts','Κόστος ανταλλακτικών €'),('period','Περίοδος αλλαγής έτη'),('service','Ετήσια συντήρηση €'),('wash','Νερό ανά πλύση m³'),('washes','Πλύσεις/έτος'),('recovery','Ανάκτηση'),('head','Πτώση πίεσης m'),('chem','Ετήσια χημικά €'),('part_h','Ώρες υδραυλικού αντικατάστασης'),('part_e','Ώρες ηλεκτρολόγου αντικατάστασης')]:o[k]=num(l,'o_'+g+k,float(o.get(k,ref[k])),.01 if k in ['q','recovery','life','period'] else 0.,1. if k=='recovery' else None)
                        o.pop('annual_override',None);o.pop('remaining',None);o.pop('replacement',None)
                    else:o={'mode':'auto'}
                if g in QUOTE_ONLY and mm!='auto':o['verified']=st.checkbox('Δηλώνω ότι διαθέτω τεκμηριωμένα στοιχεία οικιακής μονάδας για τη συγκεκριμένη χρήση και παροχή',value=o.get('verified',False),key='verified_'+g)
                o['labor_included']=st.checkbox('Εργατικά ήδη περιλαμβάνονται',value=o.get('labor_included',False),key='labor_'+g);c['overrides'][g]=o
                st.divider()
        with st.popover('Πλήρης τεχνικοοικονομικός κατάλογος (επεξεργασία / προσθήκη μοντέλων)'):
            ed=st.data_editor(pd.DataFrame(CAT),num_rows='dynamic',key='catalog_editor',use_container_width=True);c['catalog']=ed.to_dict('records')
    with st.expander('5. Μελέτες, αναλύσεις και αδειοδοτήσεις'):
        c['studies']=st.multiselect('Μελέτες Add-ons',list(STUDIES),default=c['studies'],key='studies');inp('study_rate','Χρέωση μηχανικού €/ώρα')
        for s in c['studies']:c['study_overrides'][s]=num(s+' (€)',s,float(c['study_overrides'].get(s,STUDIES[s]*c['study_rate'])))
        inp('initial_basic','Πλήθος αρχικών βασικών αναλύσεων',0);inp('initial_full','Πλήθος αρχικών εκτεταμένων αναλύσεων',0);inp('initial_special','Ειδικές αναλύσεις (€)');inp('permit','Τέλη και παράβολα (€)');st.caption('Επιλογές κόστους, όχι κρίση περί υποχρέωσης αδειοδότησης.')
    with st.expander('6. Λειτουργία, συντήρηση και αντικαταστάσεις'):
        for k,l in [('energy','Τιμή ηλεκτρικής ενέργειας €/kWh'),('lab_basic','Βασική ανάλυση €'),('lab_full','Εκτεταμένη ανάλυση €'),('routine','Βασικές αναλύσεις ανά έτος'),('extended_period','Εκτεταμένη ανάλυση ανά έτη (0=καμία)'),('special_annual','Ειδικές ετήσιες αναλύσεις €'),('extra_annual','Λοιπό ετήσιο OPEX €'),('network_tariff','Οριακή τιμή αγοράς δικτύου €/m³ (χωριστά)'),('discount','Πραγματικό προεξοφλητικό επιτόκιο %'),('vat','Πρόσθετη προσαύξηση % (0=τιμές τελικού καταναλωτή)')]:inp(k,l)
        st.caption('Τα ειδικά OPEX / ανταλλακτικά μεταφέρονται από τα μοντέλα. Μπορούν να τροποποιηθούν στην 4. Οι περίοδοι αναλύσεων είναι οικονομικές παραδοχές.')
    with st.expander('Πηγές και βαθμός τεκμηρίωσης'):
        st.caption('Οι τιμές αναφοράς δεν είναι δεσμευτικές προσφορές 2026. Αναλυτική διάκριση εμπορικών παρατηρήσεων, βιβλιογραφίας και παραδοχών.')
        st.dataframe(pd.read_csv(Path(__file__).with_name('cost_sources.csv')),hide_index=True,use_container_width=True)
        st.download_button('Πηγές κόστους (CSV)',Path(__file__).with_name('cost_sources.csv').read_bytes(),'cost_sources.csv')
    st.session_state.v3_config=c
    import json
    st.download_button('Εξαγωγή παραμέτρων σε JSON',json.dumps(c,ensure_ascii=False,indent=2).encode(),file_name='parameters_v3.json')

# Shared calculation; result tabs are strictly read-only.
@st.cache_data(show_spinner=False,max_entries=24)
def cached_eval(p,c,mode,series,monthly):return evaluate(p,c,mode,series,monthly)
@st.cache_data(show_spinner=False,max_entries=12)
def cached_sweep(p,c,mode,series,monthly,roofs,tanks,years):return sweep(p,c,mode,series,monthly,roofs,tanks,years)
result=None;error=None
if p and (manual or series):
    try:result=cached_eval(p,c,mode,series,monthly)
    except (ValueError,TypeError,KeyError,ZeroDivisionError,OverflowError) as ex:error=str(ex)
with tabs[0 if manual else 1]:
    if result:
        h=result['annual'];cols=st.columns(4)
        for col,l,v in zip(cols,['Ονομαστική χωρητικότητα','Βρόχινο νερό που αξιοποιείται','Κάλυψη ζήτησης','Αναπλήρωση από δίκτυο'],[f"{result['capacity']:g} m³",f"{h['used']:.1f} m³/έτος",f"{h['coverage']:.1f}%",f"{h['mains']:.1f} m³/έτος"]):col.metric(l,v)
        st.caption('Τελικό ισοζύγιο με απώλειες και πραγματική επιλογή εξοπλισμού της Καρτέλας 3. Η αρχική περίοδος προσομοίωσης προθερμαίνεται μέχρι σύγκλιση.')
        st.plotly_chart(px.line(pd.DataFrame(h['records']),x='date',y='storage',labels={'storage':'Απόθεμα m³','date':'Ημερομηνία'}),use_container_width=True,key='storage')
        st.download_button('Ημερήσιο ισοζύγιο CSV',pd.DataFrame(h['records']).to_csv(index=False).encode('utf-8-sig'),'daily_balance.csv')
    elif error:st.warning(error)
with tabs[2]:
    if result:
        st.subheader('Αυτόματη επιλογή εξοπλισμού')
        st.dataframe(pd.DataFrame(result['lines']).assign(Κατηγορία=lambda d:d.category.map(dict(enumerate(CATEGORIES)))).rename(columns={'name':'Εξοπλισμός / εργασία','cost':'Κόστος €'})[['Κατηγορία','Εξοπλισμός / εργασία','Κόστος €']],hide_index=True,use_container_width=True)
        st.caption(f"Αυτόματες εργατοώρες: υδραυλικός {result['labor_h']:.2f} | ηλεκτρολόγος {result['labor_e']:.2f}. Δεύτερη δεξαμενή: {result['buffer']:g} L.")
    elif error:st.warning(error)
def result_view(result):
    h=result['annual'];cols=st.columns(4)
    for col,l,v in zip(cols,['CAPEX','Ετήσιο OPEX (μέσο)','Αξιοποιούμενο νερό/έτος','Κάλυψη ζήτησης'],[euro(result['capex']),euro(result['opex']),f"{h['used']:.1f} m³",f"{h['coverage']:.1f}%"]):col.metric(l,v)
    for N,col in zip(list(HORIZONS),st.columns(2)):
        a=result['years'][N];col.metric(f'LCOW {N}ετίας','—' if a['lcow'] is None else f"{a['lcow']:.2f} €/m³");col.metric(f'Συνολικό κόστος {N}ετίας (μη προεξ.)',euro(a['nominal']));col.caption(f"Παρούσα αξία: {euro(a['pv'])} | Αντικαταστάσεις: {euro(a['replacements'])} | OPEX με συντήρηση: {euro(a['opex'])}")
    st.caption('LCOW = παρούσα αξία εγκατάστασης, λειτουργίας και αντικαταστάσεων / προεξοφλημένος ωφέλιμος όγκος βρόχινου νερού. Η αγορά νερού δικτύου δεν περιλαμβάνεται στον LCOW.')
    st.write(f"Νερό δικτύου: {h['mains']:.2f} m³/έτος · κόστος αγοράς χωριστά: {euro(result['network_cost'])}/έτος · ακάλυπτη ζήτηση: {h['unmet']:.2f} m³/έτος · απώλειες επεξεργασίας: {h['loss']:.2f} m³/έτος")
    N=st.radio('Ανάλυση κόστους κύκλου ζωής',list(HORIZONS),horizontal=True,key='result_year');a=result['years'][N]
    df=pd.DataFrame({'Κατηγορία':CATEGORIES,'Παρούσα αξία (€)':a['categories']});df['%']=df['Παρούσα αξία (€)']/a['pv']*100 if a['pv'] else 0;df['€/m³']=df['Παρούσα αξία (€)']/a['pv_volume'] if a['pv_volume'] else None
    st.dataframe(df,hide_index=True,use_container_width=True);st.plotly_chart(px.bar(df,x='Παρούσα αξία (€)',y='Κατηγορία',orientation='h'),use_container_width=True,key='category_chart')
    for i,cat in enumerate(CATEGORIES):
        with st.expander(cat):
            if i<5:st.dataframe(pd.DataFrame([x for x in result['lines'] if x['category']==i],columns=['category','name','cost'])[['name','cost']],hide_index=True,use_container_width=True)
            else:
                st.write('Τακτικές ετήσιες δαπάνες (χωρίς την προαιρετική προσαύξηση)');st.dataframe(pd.DataFrame(result['annual_ops']),hide_index=True,use_container_width=True)
                st.caption(f"Μέση περιοδική συντήρηση {euro(result['maintenance_annual'])}/έτος. Οι ταμειακές ροές χρεώνονται στο πραγματικό έτος τους.")
                st.write('Περιοδικές δαπάνες και αντικαταστάσεις');st.dataframe(pd.DataFrame(a['schedule']),hide_index=True,use_container_width=True)
    with st.expander('Παραδοχές, προϋποθέσεις και περιορισμοί',expanded=True):
        for w in result['warnings']:st.write('• '+w)
    st.download_button('Αναλυτικές αρχικές δαπάνες CSV',pd.DataFrame(result['lines']).to_csv(index=False).encode('utf-8-sig'),'capex_v3.csv');st.download_button('Ταμειακές ροές CSV',pd.DataFrame(a['flows']).to_csv(index=False).encode('utf-8-sig'),f'cashflows_{N}.csv')
for j in [3,4]:
    with tabs[j]:
        st.header(f'{j+1}. Οικονομικά αποτελέσματα')
        if (j==3)!=manual:active_notice()
        elif result:result_view(result)
        else:st.info(error or 'Συμπληρώστε τα δεδομένα της ενεργής μεθόδου.')

def graph_view():
    st.caption('Οι επιλογές χρήσης, ποιότητας, εξοπλισμού και μοναδιαίων τιμών διατηρούνται. Κάθε συνδυασμός υπολογίζεται εκ νέου. Ο στόχος εφαρμόζεται μετά τον υπολογισμό.')
    N=st.radio('Ορίζοντας',list(HORIZONS),index=1,horizontal=True,key='graph_N')
    goal=st.selectbox('Κριτήριο',['Ελάχιστο €/m³','Επιθυμητό €/m³','Μέγιστη αξιοποίηση βρόχινου νερού','Μέγιστο ποσοστό αξιοποίησης συλλογής','Επιθυμητή κάλυψη'])
    use_target=st.checkbox('Φίλτρο οικονομικού στόχου',value=goal=='Επιθυμητό €/m³',key='target_on');target=num('Μέγιστο επιθυμητό €/m³','target',4.,.01,10000.) if use_target or goal=='Επιθυμητό €/m³' else None
    coverage=num('Ελάχιστη κάλυψη (%)','coverage',70. if goal=='Επιθυμητή κάλυψη' else 0.,0.,100.)
    with st.expander('Εύρος διερεύνησης',expanded=True):
        if c['roof_mode']=='quote':st.caption('Στέγη με συνολική προσφορά: σταθερή επιφάνεια, για να μην επεκτείνεται αυθαίρετα η προσφορά.')
        maxroof=num('Μέγιστη εφικτή επιφάνεια συλλογής (m²)','maxroof',max(300.,p.roof),p.roof,3000.) if c['roof_mode']!='quote' else p.roof
        minroof=num('Ελάχιστη επιφάνεια (m²)','minroof',min(50.,p.roof),1.,maxroof) if c['roof_mode']!='quote' else p.roof
        step=num('Βήμα επιφάνειας (m²)','roofstep',50.,10.,1000.);roofs=sorted(set([float(x) for x in range(int(minroof),int(maxroof)+1,max(1,int(step))) if x>=minroof]+[p.roof,minroof,maxroof]));
        if c['roof_mode']=='quote':roofs=[p.roof]
        if c['tank_mode']!='new' or c['tank_price_override']>=0 or c['earth_mode']=='quote' or c['pipe_mode']=='quote' or c['electrical_mode']=='quote':tanks=[p.requested];st.caption('Σταθερή χωρητικότητα για υφιστάμενη στέρνα ή εφάπαξ προσφορά εγκατάστασης.')
        else:
            vals=sorted(set([v*c['tank_usable'] for v,_ in tanks_for(c)]+[p.requested]));tanks=st.multiselect('Μεγέθη αναφοράς (ωφέλιμα m³)',vals,default=vals,format_func=lambda x:f'{x:g}',key='sweep_tanks');
            extras=st.text_input('Πρόσθετα μεγέθη προς προσομοίωση (m³, χωρισμένα με κόμμα)',key='extra_tanks')
            if extras:
                try:tanks=sorted(set(tanks+[float(x.strip()) for x in extras.split(',') if float(x.strip())>0]))
                except ValueError:st.warning('Χρησιμοποιήστε αριθμούς με τελεία για δεκαδικά.')
        if c['pipe_mode']=='quote' or c['electrical_mode']=='quote':roofs=[p.roof];st.caption('Σταθερή επιφάνεια λόγω εφάπαξ προσφοράς εγκατάστασης.')
        if c['roof_mode']=='existing' and maxroof>p.roof:st.warning('Μεγαλύτερη ήδη κατάλληλη επιφάνεια αποτελεί υποθετική διαφορετική κατοικία, όχι δωρεάν επέκταση της υπάρχουσας στέγης.')
        st.write(f'{len(roofs)*len(tanks)} συνδυασμοί στέγης × χωρητικότητας')
    if not tanks:st.info('Επιλέξτε τουλάχιστον μία χωρητικότητα.');return
    if len(roofs)*len(tanks)>600:st.warning('Περιορίστε το πλέγμα σε έως 600 συνδυασμούς ανά εκτέλεση.');return
    key=(p,repr(c),mode,repr(series),repr(monthly),tuple(roofs),tuple(tanks),N)
    if st.button('Υπολογισμός σεναρίων',type='primary'):
        with st.spinner('Επανυπολογισμός υδρολογίας και οικονομικών ανά συνδυασμό'):
            st.session_state['sweep_result']=(key,cached_sweep(p,c,mode,series,monthly,roofs,tanks,N))
    if st.session_state.get('sweep_result',(None,None))[0]!=key:st.info('Εκτελέστε την αναζήτηση για τα ενεργά δεδομένα.');return
    raw=pd.DataFrame(st.session_state.sweep_result[1]);valid=raw[raw.valid].copy();st.caption(f'{len(valid)} υπολογίσιμα / {len(raw)} σενάρια. «Υπολογίσιμο» δεν σημαίνει πιστοποιημένο ή αδειοδοτημένο.')
    if valid.empty:st.error('Κανένα υπολογίσιμο σενάριο.');st.dataframe(raw);return
    valid['εντός στόχου']=(valid.cost<=target if target is not None else True)&(valid.coverage>=coverage)
    filtered=valid[valid['εντός στόχου']].sort_values(['used','cost'],ascending=[False,True]) if goal=='Μέγιστη αξιοποίηση βρόχινου νερού' else valid[valid['εντός στόχου']].sort_values(['utilization','cost'],ascending=[False,True]) if goal=='Μέγιστο ποσοστό αξιοποίησης συλλογής' else valid[valid['εντός στόχου']].sort_values(['cost','used'],ascending=[True,False]);best=valid.loc[valid.cost.idxmin()];wet=valid.loc[valid.used.idxmax()]
    a,b,d=st.columns(3);a.metric('Ελάχιστο υπολογισμένο LCOW',f'{best.cost:.2f} €/m³');a.caption(f'Στέγη {best.roof:g} m² · στέρνα {best.tank:g} m³');b.metric('Μέγιστη αξιοποίηση',f'{wet.used:.1f} m³/έτος');d.metric('Σενάρια εντός κριτηρίων',len(filtered))
    if filtered.empty:st.warning('Κανένα σενάριο εντός των κριτηρίων. Οι τιμές δεν τροποποιούνται για να επιτευχθεί ο στόχος.')
    else:
        x=filtered.iloc[0];st.success(f'Πρώτο σενάριο βάσει κριτηρίου: στέγη {x.roof:g} m², στέρνα {x.tank:g} m³, {x.cost:.2f} €/m³, {x.coverage:.1f}% κάλυψη, {x.used:.1f} m³/έτος.')
    def line(df,x,y,title,color=None):
        fig=px.line(df.sort_values(x),x=x,y=y,color=color,markers=True,title=title,labels={'tank':'Χωρητικότητα m³','roof':'Στέγη m²','cost':'LCOW €/m³','used':'Αξιοποιούμενο m³/έτος','coverage':'Κάλυψη %','overflow':'Υπερχείλιση m³/έτος'})
        if y=='cost' and target is not None:fig.add_hline(y=target,line_dash='dash',annotation_text='Στόχος')
        st.plotly_chart(fig,use_container_width=True,key='fig_'+title)
    st.subheader('1. Χωρητικότητα και κόστος ανά m³');near=valid[valid.roof==min(valid.roof.unique(),key=lambda x:abs(x-p.roof))];line(near,'tank','cost','Χωρητικότητα – LCOW (τρέχουσα στέγη)')
    st.subheader('2. Επιφάνεια στέγης και κόστος');d=valid.copy();d['Χωρητικότητα']=d.tank.map(lambda x:f'{x:g} m³');line(d,'roof','cost','Επιφάνεια – LCOW','Χωρητικότητα')
    st.subheader('3. Κάλυψη και κόστος');fig=px.scatter(valid,x='coverage',y='cost',color='εντός στόχου',hover_data=['roof','tank','used','capex']);
    if target is not None:fig.add_hline(y=target,line_dash='dash')
    fig.update_layout(xaxis_title='Κάλυψη %',yaxis_title='LCOW €/m³');st.plotly_chart(fig,use_container_width=True,key='coverage_plot')
    # Pareto frontier, maximize coverage and minimize cost.
    pareto=[];high=-1
    for _,x in valid.sort_values(['cost','coverage'],ascending=[True,False]).iterrows():
        if x.coverage>high+1e-8:pareto.append(x);high=x.coverage
    st.caption('Μέτωπο Pareto (κόστος–κάλυψη)');st.dataframe(pd.DataFrame(pareto)[['roof','tank','coverage','used','cost']],hide_index=True,use_container_width=True)
    st.subheader('4. Αξιοποίηση και υπερχείλιση');fig=px.line(near.sort_values('tank'),x='tank',y=['used','overflow'],markers=True,labels={'tank':'Χωρητικότητα m³','value':'m³/έτος','variable':'Μέγεθος'});st.plotly_chart(fig,use_container_width=True,key='water_plot')
    st.subheader('5. Χάρτης οικονομικής βιωσιμότητας');pivot=valid.pivot_table(index='tank',columns='roof',values='cost',aggfunc='min').sort_index();fig=go.Figure(go.Heatmap(z=pivot.values,x=pivot.columns,y=pivot.index,colorscale='RdYlGn_r',colorbar=dict(title='€/m³'),hovertemplate='Στέγη %{x} m²<br>Στέρνα %{y} m³<br>LCOW %{z:.2f}<extra></extra>'));fig.update_layout(xaxis_title='Στέγη m²',yaxis_title='Στέρνα m³');st.plotly_chart(fig,use_container_width=True,key='heatmap')
    if target is not None or coverage>0:
        flags=valid.assign(ok=valid['εντός στόχου'].astype(int)).pivot_table(index='tank',columns='roof',values='ok',aggfunc='max');fig=go.Figure(go.Heatmap(z=flags.values,x=flags.columns,y=flags.index,zmin=0,zmax=1,colorscale=[[0,'#e0aaa4'],[.499,'#e0aaa4'],[.5,'#4c996b'],[1,'#4c996b']],showscale=False));fig.update_layout(title='Εντός κριτηρίων (πράσινο) / εκτός (κόκκινο)',xaxis_title='Στέγη m²',yaxis_title='Στέρνα m³');st.plotly_chart(fig,use_container_width=True,key='flags')
    with st.expander('Πρόσθετοι χάρτες συνδυασμών'):
        opts=['Κάτοικοι × Στέγη']+(['Βροχόπτωση × Στέρνα','Ανομβρία × Στέρνα'] if manual else [])
        axis=st.selectbox('Εναλλακτικοί άξονες',opts,key='alternative_axes')
        altkey=(key,axis)
        if st.button('Υπολογισμός πρόσθετου χάρτη'):
            rr=[]
            with st.spinner('Νέες πλήρεις προσομοιώσεις'):
                if axis=='Κάτοικοι × Στέγη':
                    for npeople in sorted(set([1,2,4,6,8,p.people])):
                        for v in sweep(replace(p,people=npeople),c,mode,series,monthly,roofs,[p.requested],N):rr.append({**v,'axis_x':v['roof'],'axis_y':npeople})
                else:
                    vals=[200,400,600,800,1000,1200,1400] if axis.startswith('Βροχόπτωση') else [0,60,120,180,240,300,330]
                    for val in vals:
                        pp=replace(p,rain=val,dry=min(p.dry,364)) if axis.startswith('Βροχόπτωση') else replace(p,dry=val)
                        for v in sweep(pp,c,mode,None,monthly,[p.roof],tanks,N):rr.append({**v,'axis_x':val,'axis_y':v['tank']})
            st.session_state['alt_heat']=(altkey,rr)
        if st.session_state.get('alt_heat',(None,))[0]==altkey:
            dd=pd.DataFrame(st.session_state.alt_heat[1]);dd=dd[dd.valid]
            if not dd.empty:
                pp=dd.pivot_table(index='axis_y',columns='axis_x',values='cost',aggfunc='min');fig=go.Figure(go.Heatmap(z=pp.values,x=pp.columns,y=pp.index,colorscale='RdYlGn_r',colorbar=dict(title='€/m³')));fig.update_layout(title=axis,xaxis_title='Στέγη (m²)' if axis.startswith('Κάτοικοι') else 'Βροχόπτωση (mm)' if axis.startswith('Βροχόπτωση') else 'Ανομβρία (ημέρες)',yaxis_title='Κάτοικοι' if axis.startswith('Κάτοικοι') else 'Στέρνα (m³)');st.plotly_chart(fig,use_container_width=True,key='alt_heat_plot')
                if target is not None:st.dataframe(dd[(dd.cost<=target)&(dd.coverage>=coverage)][['axis_x','axis_y','roof','tank','used','coverage','cost']],hide_index=True)
            else:st.warning('Κανένα υπολογίσιμο σενάριο.')
    st.subheader('6. Κατανομή κόστους ανά m³ – οικονομικότερο σενάριο');b=cached_eval(replace(p,roof=float(best.roof),requested=float(best.requested)),c,mode,series,monthly);a=b['years'][N];df=pd.DataFrame({'Κατηγορία':CATEGORIES,'€/m³':[v/a['pv_volume'] for v in a['categories']]});st.plotly_chart(px.bar(df,x='€/m³',y='Κατηγορία',orientation='h'),use_container_width=True,key='best_breakdown');st.write(f"LCOW 25ετίας {b['years'][25]['lcow']:.2f} €/m³ · 50ετίας {b['years'][50]['lcow']:.2f} €/m³")
    st.subheader('7. Επίδραση βροχόπτωσης και ανομβρίας')
    if manual:
        if st.button('Υπολογισμός κλιματικής ευαισθησίας'):
            with st.spinner('Κλιματικές προσομοιώσεις'):
                rainrows=[];dryrows=[]
                for rain in [200,400,600,800,1000,1200,1400]:
                    for roof in sorted(set([100.,200.,300.,p.roof])):
                        if c['roof_mode']=='quote' and roof!=p.roof:continue
                        for r in sweep(replace(p,rain=rain,dry=min(p.dry,364)),c,mode,None,monthly,[roof],[p.requested],N):rainrows.append({**r,'rain':rain,'Στέγη':f'{roof:g} m²'})
                for dry in [0,30,60,90,120,150,180,210,240,270,300,330]:
                    for r in sweep(replace(p,dry=dry),c,mode,None,monthly,[p.roof],[p.requested],N):dryrows.append({**r,'dry':dry})
                st.session_state['climate']=(key,rainrows,dryrows)
        if st.session_state.get('climate',(None,))[0]==key:
            _,rr,dd=st.session_state.climate;line(pd.DataFrame(rr).query('valid'),'rain','cost','Βροχόπτωση (mm/έτος) – LCOW','Στέγη');line(pd.DataFrame(dd).query('valid'),'dry','cost','Ανομβρία (ημέρες) – LCOW')
    else:
        st.caption('Ιστορική ετήσια διακύμανση από την επιλεγμένη χρονοσειρά. Δεν αντικαθιστούμε αυθαίρετα την ιστορική βροχή με τεχνητές τιμές.')
        st.plotly_chart(px.bar(pd.DataFrame(b['annual']['annual']),x='year',y='used',labels={'year':'Έτος','used':'Βρόχινο νερό m³'}),use_container_width=True,key='hist_used')
    st.subheader('8. Συγκριτική επίδραση επεξεργασίας (ανεξάρτητη ανάλυση)')
    if st.button('Σύγκριση ενδεικτικών διαμορφώσεων'):
        rr=[]
        for name,use,uses,addons in [('Άρδευση','other',['Άρδευση'],[]),('WC','other',['WC'],[]),('Basic ανθρώπινης χρήσης','human',['WC'],[]),('Basic + UF','human',['WC'],['uf'])]:
            cc=deepcopy(c);cc.update(use=use,uses=uses,addons=addons,quality_problems=[],basic_mode='auto',approval=False,initial_full=0,routine=1 if use=='human' else 0,extended_period=0)
            try:r=evaluate(p,cc,mode,series,monthly,False);rr.append(dict(Σενάριο=name,LCOW=r['years'][N]['lcow'],Όγκος=r['annual']['used']))
            except ValueError as ex:rr.append(dict(Σενάριο=name,LCOW=None,Σημείωση=str(ex)))
        st.session_state['treatment_compare']=(key,rr)
    if st.session_state.get('treatment_compare',(None,))[0]==key:
        df=pd.DataFrame(st.session_state.treatment_compare[1]);st.plotly_chart(px.bar(df,x='LCOW',y='Σενάριο',orientation='h'),use_container_width=True,key='compare');st.dataframe(df,hide_index=True);st.caption('Ίδια δηλωμένη ζήτηση για συγκριτικούς λόγους. Άλλες χρήσεις μπορεί να έχουν διαφορετική πραγματική ζήτηση· δεν αποτελούν ισοδύναμη ποιότητα νερού ή πρόταση κατάργησης αναγκαίας επεξεργασίας.')
    st.subheader('9. Αντίστροφη οικονομική διαστασιολόγηση')
    if target is not None:
        maxcap=target*a['pv_volume']-a['pv_opex']-a['pv_replacements'];st.metric('Μέγιστο CAPEX βάσει στόχου (στο οικονομικότερο σενάριο)',euro(maxcap) if maxcap>=0 else 'Μη εφικτό');st.caption(f'Πραγματικό CAPEX {euro(b["capex"])}. Οι μελλοντικές δαπάνες παραμένουν σταθερές σε αυτόν τον αντίστροφο υπολογισμό.')
    else:st.caption('Ενεργοποιήστε οικονομικό στόχο για τον αντίστροφο υπολογισμό.')
    st.subheader('10. Όλα τα σενάρια εντός κριτηρίων');columns=['roof','tank','used','coverage','utilization','cost','capex','opex','mains','unmet','pv','total','buffer'];st.dataframe(filtered[columns],hide_index=True,use_container_width=True);st.download_button('Εξαγωγή επιλεγμένων σεναρίων CSV (Excel)',filtered.to_csv(index=False).encode('utf-8-sig'),'selected_scenarios.csv');st.download_button('Εξαγωγή όλων των σεναρίων CSV',raw.to_csv(index=False).encode('utf-8-sig'),'all_scenarios.csv')
    from io import BytesIO
    out=BytesIO()
    with pd.ExcelWriter(out,engine='openpyxl') as writer:
        filtered.to_excel(writer,sheet_name='Εντός στόχου',index=False);raw.to_excel(writer,sheet_name='Όλα τα σενάρια',index=False)
    st.download_button('Εξαγωγή αποτελεσμάτων Excel (.xlsx)',out.getvalue(),'scenarios_v3.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    with st.expander('Μη υπολογίσιμα σενάρια και λόγοι αποκλεισμού'):st.dataframe(raw[~raw.valid],hide_index=True,use_container_width=True)
for j in [5,6]:
    with tabs[j]:
        st.header(f'{j+1}. Διαγράμματα και βελτιστοποίηση')
        if (j==5)!=manual:active_notice()
        elif p and (manual or series):graph_view()
        else:st.info('Απαιτείται ενεργή χρονοσειρά.')
