"""Generate the readable provenance ledger for this revision."""
import csv
from engine import *
rows=[]
def add(parameter,original,year,link,reference,method,grade):
    rows.append([parameter,original,year,link,reference,method,grade])
eur='https://www.eurasco.gr/eshop.html'
wisy='https://wisy-water.com/gr/dexamenes/?p=1'
pol='https://impet.net.pl/zbiornik-na-deszczowke-7000l-bolt/ | https://sklep.hydrotechnikams.pl/pl/p/Zbiornik-podziemny-plaski-na-deszczowke-7000L-Flat-XL-/267'
fr='https://www.leroymerlin.fr/produits/cuve-de-recuperation-eau-de-pluie-a-enterrer-flat-5000-l-80118555.html | https://www.normequip.com/167842-cuve-enterrees-recuperatrice-d-eau-de-pluie.html'
chios='https://www.mdpi.com/2073-4441/14/5/716'
italy='https://www.mdpi.com/2073-4441/8/1/18'
for typ in TANK_TYPES:
    for use in ('other','human'):
        for v,price in tank_points(typ,use):
            original='Μη διαθέσιμη ακριβής προσφορά';year='2026 (προμελέτη)';url='';grade='C'
            method='Παραδοχή καμπύλης προμελέτης· απαιτείται προσφορά.'
            if typ=='plastic_above':
                url=eur;original={2.5:'530 €',3:'590 €',5:'610 €',8:'950 €',10:'1010–1170 €',20:'2045 €',25:'2525 €',30:'3525 €'}.get(v,'Παρεμβολή/εκτίμηση')
                method='Τιμή ελληνικού καταλόγου χωρίς ΦΠΑ × 1,24 όπου υπάρχει σημείο· λοιπά μεγέθη εκτίμηση.'
                if use=='human':method+=' +10% προσωρινό περιθώριο για υλικά κατάλληλα για πόσιμο· όχι πιστοποίηση.'
                elif original!='Παρεμβολή/εκτίμηση':grade='B'
            elif typ=='plastic_below':
                url=wisy+' | '+pol+' | '+fr
                original=('WISY 5 m³ 2296 €, 7,5 m³ 2971 €, 10 m³ 3316–3745 €' if use=='human' else '5 m³ 2150–2474 € (Γαλλία), 7 m³ ~1450 € (Πολωνία), 10 m³ 3316–3745 € (WISY)')
                method='Συνθετική αντιπροσωπευτική καμπύλη ΕΕ· όχι στατιστικός μέσος, όχι ελληνική προσφορά, συνήθης μεταφορά στην εγκατάσταση.'
                grade='C' if v>10 or v<5 else 'B/C'
            else:
                url=italy+' | '+chios;original='Βιβλιογραφικά συνολικά κόστη εγκαταστάσεων, όχι διακριτή σημερινή τιμή αγοράς.'
                method='Μηχανική παραδοχή με βιβλιογραφική τάξη μεγέθους· απαιτείται ελληνική προσφορά.'
            add(f'{TANK_TYPES[typ]} · {use} · {v:g} m³',original,year,url,price,method,grade)
    b,r=INSTALL[typ]
    add(f'{TANK_TYPES[typ]} · εγκατάσταση','Ιστορικές συνολικές εργασίες· όχι διαχωρισμένος τιμοκατάλογος','2016/2022; εκτίμηση 2026',italy+' | '+chios,f'{b}+{r}×V €','Τυπικό έδαφος, συνήθης παράδοση/βάση/τοποθέτηση· όχι νέα υδραυλικά/ηλεκτρολογικά','C')
    add(f'{TANK_TYPES[typ]} · διάρκεια ζωής','Δεν αποτελεί εγγύηση','2026', '',f'{LIFE[typ]} έτη','Παραδοχή σε πραγματικούς όρους, επεξεργάσιμη','C')
uvspec='https://viqua.com/wp-content/uploads/LIT520329R_SpecSheet.pdf'
for x in CAT:
    g=x['group'];url='';original='Προηγούμενος κατάλογος V3/V8· ατεκμηρίωτα στοιχεία ως εκτιμήσεις';grade='C';method='Ενδεικτική τιμή και παραδοχές εγκατάστασης/αναλωσίμων· ελέγχονται ανά περίπτωση.'
    if g=='uv':
        url=uvspec+' | '+('https://www.wasser-expert.de/uv-lampe-viqua-sterilight-vh-200-35-w/' if '200' in x['name'] else 'https://www.atriashop.eu/uv-lampa--viqua-vh410/')+' | https://www.atriashop.eu/uv-lamp-viqua-s200rl-ho/'
        original='509,30 € / 617,07 € μονάδα, 116 € / 112,93 € λυχνία, χωρίς ΦΠΑ';grade='B/C';method='×1,24 για τιμή καταναλωτή. Παροχή 40 mJ/cm² υπό συνθήκες UVT κατασκευαστή, εργατικά/διάρκεια ως παραδοχές.'
    elif g=='sediment':
        url='https://www.filtro.gr/images/usrImage/10-07-2024-16-28-668ea89f3c1c0.pdf';original='185 € διπλό κέλυφος + 2×21 € χωρίς ΦΠΑ για φυσίγγια';grade='B/C';method='185+2×21×1,24. 3 m³/h, 2 αλλαγές/έτος: ενδεικτικά, απαιτείται έλεγχος.'
    elif g in QUOTE_ONLY:
        grade='D';method='Δεν χρησιμοποιείται για αυτόματη κοστολόγηση. Απαιτεί πραγματική προσφορά/δήλωση υπάρχουσας κατάλληλης μονάδας.'
    add(x['name'],original,'2024–2026 / προγενέστερη έρευνα',url,x['price'],method,grade)
    add(x['name']+' · OPEX',f"Αναλώσιμα {x['parts']} €/ {x['period']} έτη, υπηρεσία {x['service']} €/έτος, χημικά {x['chem']} €/έτος",'2026',url,f"{x['power']} W λειτουργία / {x['standby']} W αναμονή; ζωή {x['life']} έτη",'Παραδοχές όπου δεν υπάρχει τεκμηριωμένο κόστος, editable.','D' if g in QUOTE_ONLY else 'C')
for x in DATA['pumps'][:3]:
    add(x['name'],x['notes'],'Προηγούμενος V8',x['source']+' | '+x['technical'],round(x['price']*1.24,2),'Επαναφορά ΦΠΑ 24%, σημείο Q/H προς επιβεβαίωση.','B/C')
for name,price,_ in DAB:
    add(name,str(price)+' € καθαρή παραδοχή','V3','',price*1.24,'Εκτίμηση ×1,24 και παρεμβολή καμπύλης Q/H V3','C')
for k,label in {'roof_unit':'Διαμόρφωση στέγης €/m²','pipe_lengths':'Μήκη αναφοράς m','pipe_rates':'Υλικά σωληνώσεων €/m','plumber':'Υδραυλικός €/ώρα','electrician':'Ηλεκτρολόγος €/ώρα','productivity':'Παραγωγικότητα m/ώρα','fittings':'Προσαύξηση εξαρτημάτων','electric_base':'Πίνακας προστασίας','electric_per_device':'Υλικά ανά συσκευή','electric_base_hours':'Βασικές ώρες ηλεκτρολόγου','cable_rate':'Καλώδιο €/m','cable_length':'Μήκος καλωδίου','pump_service':'Συντήρηση αντλίας','pump_eff':'Απόδοση αντλίας','pump_life':'Διάρκεια αντλίας έτη','energy':'Ρεύμα €/kWh','lab_basic':'Βασική ανάλυση','lab_full':'Εκτεταμένη ανάλυση','study_rate':'Μηχανικός €/ώρα','buffer_price_l':'Δεξαμενή επεξεργασμένου €/L','buffer_life':'Ζωή δεύτερης δεξαμενής','buffer_pipe_length':'Μήκος πρόσθετων συνδέσεων','buffer_pipe_rate':'Τιμή πρόσθετων σωληνώσεων','buffer_clean_period':'Καθαρισμός δεύτερης δεξαμενής ανά έτη','first_flush_price20':'First flush 20L','first_flush_price40':'First flush 40L','leaf_price':'Φυλλοπαγίδα','tank_clean_period':'Καθαρισμός ανά έτη','discount':'Πραγματικό προεξοφλητικό %'}.items():
    add(label,'Εκτίμηση προμελέτης, όχι απευθείας αναλυτική προσφορά','2026',italy+' | '+chios if k in ('pipe_rates','plumber','electrician','roof_unit') else '',str(DEFAULT[k]),'Επεξεργάσιμη παραδοχή· χωρίς αυθαίρετη προσαρμογή σε holdout.','C')
add('Περιοδικός καθαρισμός στέρνας','80–450 € κατά μέγεθος','2026','','80/150/250/350/450 €','Βηματική εκτίμηση, όχι προσφορά','C')
add('Προφίλτρα συλλογής','79/206/279/315/459/4172 €','V3','','Βλ. επιλογή κατά επιφάνεια','Προηγούμενος κατάλογος, προς επιβεβαίωση· μια κατάλληλη μονάδα','C')
with open('cost_sources.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['Παράμετρος','Αρχικό στοιχείο','Έτος / βάση','Πηγή','Τιμή αναφοράς (€ ή μονάδα)','Μεθοδολογία προσαρμογής','Τεκμηρίωση']);w.writerows(rows)
