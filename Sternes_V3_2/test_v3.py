import unittest
from engine import *
from rain_data import parse_csv,validate
from pathlib import Path
class V3Test(unittest.TestCase):
    def test_balance_all_strategies(self):
        for mode in [1,2,3]:
            c=config();c['addons']=['ro'];c['overrides']['ro']={'mode':'quote','verified':True,'price':1200.,'q':.25,'recovery':.6};r=evaluate(Inputs(),c,mode);h=r['annual']
            self.assertAlmostEqual(h['rain_balance'],0,places=7)
            self.assertAlmostEqual(h['used']+h['network_consumed']+h['unmet'],h['demand'],places=7)
            self.assertAlmostEqual(h['raw_processed'],h['delivered']+h['loss'],places=7)
            self.assertLessEqual(h['used'],h['inflow']+1e-6)
            if mode==3:self.assertAlmostEqual(h['mains'],0)
    def test_cost_categories(self):
        r=evaluate(Inputs(),config())
        for N,a in r['years'].items():
            self.assertAlmostEqual(sum(a['categories']),a['pv'])
            self.assertAlmostEqual(a['pv']/a['pv_volume'],a['lcow'])
            self.assertAlmostEqual(r['capex']+a['opex']+a['replacements'],a['nominal'])
            self.assertTrue(all(x['time']<N for x in a['schedule']))
    def test_no_refill(self):
        r=evaluate(Inputs(),config(),3);self.assertFalse(any(x['group']=='refill' for x in r['selected']))
    def test_buffer(self):
        c=config();self.assertEqual(evaluate(Inputs(),c)['buffer'],0);c['addons']=['ro'];c['overrides']['ro']={'mode':'quote','verified':True,'price':1200.,'q':.25,'recovery':.6};r=evaluate(Inputs(),c);self.assertGreater(r['buffer'],0);self.assertTrue(any('Πρόσθετη αντλία' in x['name'] for x in r['lines']))
    def test_existing(self):
        c=config();c.update(tank_mode='existing',tank_existing_op=100,tank_existing_replacement=1000,tank_remaining=5,tank_initial_clean=False);r=evaluate(Inputs(requested=4.2),c);self.assertAlmostEqual(r['capacity'],4.2);self.assertEqual(sum(x['cost'] for x in r['lines'] if x['category']==1),0);self.assertTrue(any('Υφιστάμενη στέρνα' in x['name'] and x['time']==5 for x in r['years'][25]['schedule']))
    def test_existing_device(self):
        c=config();c['overrides']['uv']={'mode':'existing','annual_override':77,'replacement':600,'remaining':3};r=evaluate(Inputs(),c);uv=[x for x in r['selected'] if x['group']=='uv'][0];self.assertEqual(uv['price'],0);self.assertTrue(any(x['cost']==77 and 'UV' not in x['name'] or x['cost']==77 for x in r['annual_ops']));self.assertTrue(any(x['time']==3 and 'VIQUA' in x['name'] for x in r['years'][25]['schedule']))
    def test_labor(self):
        c=config();a=evaluate(Inputs(),c);c['sensors']=['level'];b=evaluate(Inputs(),c);self.assertGreater(b['labor_e'],a['labor_e']);self.assertGreater(b['capex'],a['capex'])
    def test_duplicate_addon(self):
        c=config();a=evaluate(Inputs(),c);c['addons']=['uv','sediment'];b=evaluate(Inputs(),c);self.assertAlmostEqual(a['capex'],b['capex'])
    def test_history(self):
        rr=parse_csv(Path('example_rainfall.csv').read_bytes());rr=validate(rr,date(2024,1,1),date(2024,12,31));r=evaluate(Inputs(),config(),1,rr);self.assertEqual(len(r['annual']['records']),366);self.assertAlmostEqual(r['annual']['rain_balance'],0,places=6)
    def test_sweep(self):
        c=config();r=sweep(Inputs(),c,1,roofs=[100,200],tanks=[3,5],years=25);self.assertEqual(len(r),4);self.assertTrue(all(x['valid'] for x in r));self.assertEqual(len({x['capex'] for x in r}),4)
    def test_zero_rain(self):
        r=evaluate(Inputs(rain=0),config());self.assertIsNone(r['years'][25]['lcow'])
    def test_discount_zero(self):
        c=config();c['discount']=0;r=evaluate(Inputs(),c);self.assertAlmostEqual(r['years'][25]['pv'],r['years'][25]['nominal'])
    def test_water_safety_warning(self):
        r=evaluate(Inputs(),config());self.assertTrue(any('μη επιβεβαιωμένη' in s for s in r['warnings']))
    def test_reference_curve(self):
        c=config();c.update(use='other',uses=['Άρδευση'])
        for typ in TANK_TYPES:
            c['tank_type']=typ
            prices=[select_tank(Inputs(requested=v),c)[1] for v in (3,5,10,20,40)]
            self.assertEqual(prices,sorted(prices))
            self.assertGreater(prices[-1],prices[-2])
        c.update(tank_price_override=888.)
        self.assertEqual(select_tank(Inputs(requested=5),c)[1],888.)
    def test_quote_capacity(self):
        c=config();c.update(tank_mode='quote',tank_custom=2.,tank_quote=1000.)
        with self.assertRaises(ValueError):evaluate(Inputs(requested=5),c)
    def test_minimal_irrigation(self):
        c=config();c.update(use='other',uses=['Άρδευση'],first_flush_mode='none',routine=0.)
        r=evaluate(Inputs(requested=5),c,3)
        self.assertFalse(any(x['group'] in ADDONS for x in r['selected']))
        self.assertEqual(r['buffer'],0)
    def test_quality_problem_mapping(self):
        c=config();c['quality_problems']=['Θολότητα / αιωρούμενα στερεά']
        self.assertIn('turbidity',treatment_groups(c))
        c['quality_problems']=['Νιτρικά']
        with self.assertRaisesRegex(ValueError,'οικιακή'):evaluate(Inputs(),c)
    def test_cheapest_eligible_and_buffer(self):
        c=config();self.assertEqual(choice('uv',1.5,c)['name'],'VIQUA VH200')
        self.assertEqual(choice('uv',2.5,c)['name'],'VIQUA VH410')
        self.assertEqual(choice('uv',4.,c)['name'],'VIQUA VH410')
        c['addons']=['uf'];c['q_mode']='manual';c['q']=2.8
        c['pump_mode']='quote';c['buffer_pump_mode']='quote'
        c['buffer_type']='plastic_below'
        r=evaluate(Inputs(),c,3)
        self.assertGreater(r['buffer'],0)
        self.assertTrue(any('χωματουργικά δεύτερης' in x['name'] for x in r['lines']))
        self.assertTrue(any('Δεύτερη δεξαμενή' in x['name'] and x['group']=='float' for x in r['selected']))
        c['buffer_mode']='none'
        with self.assertRaisesRegex(ValueError,'αιχμή'):evaluate(Inputs(),c,3)
    def test_existing_pipe_scope(self):
        c=config();r=evaluate(Inputs(),c);c.update(existing_inlet=True,existing_distribution=True,existing_overflow=True)
        s=evaluate(Inputs(),c);self.assertLess(s['capex'],r['capex']);self.assertLess(s['labor_h'],r['labor_h'])
    def test_annual_maintenance_and_lifecycle(self):
        c=config();r=evaluate(Inputs(),c)
        self.assertGreater(r['maintenance_annual'],0)
        self.assertAlmostEqual(r['opex'],r['regular_opex']+r['maintenance_annual'])
        self.assertEqual(set(r['years']),{25,50})
        for n,a in r['years'].items():
            self.assertAlmostEqual(sum(x['opex'] for x in a['flows']),a['opex'])
            self.assertAlmostEqual(sum(x['replacements'] for x in a['flows']),a['replacements'])
            self.assertAlmostEqual(sum(x['cost'] for x in a['schedule'] if x['kind']=='replacement'),a['replacements'])
            self.assertAlmostEqual(sum(x['cost'] for x in a['schedule'] if x['kind']=='maintenance')+n*r['regular_opex'],a['opex'])
    def test_people_flow(self):
        c=config();self.assertGreater(demand_flow(Inputs(people=8),c),demand_flow(Inputs(people=4),c))
        c.update(q_mode='manual',q=2.);self.assertEqual(demand_flow(Inputs(people=8),c),2.)
if __name__=='__main__':unittest.main()

