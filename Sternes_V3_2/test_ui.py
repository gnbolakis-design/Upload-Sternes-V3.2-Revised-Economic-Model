"""Smoke tests on actual Streamlit app, not only economic engine."""
from streamlit.testing.v1 import AppTest
from pathlib import Path
import logging
logging.getLogger('streamlit').setLevel(logging.ERROR)
def good(at,name):
    assert not at.exception, (name,[e.message for e in at.exception])
    print(name,'OK')
at=AppTest.from_file(str(Path(__file__).with_name('app.py')),default_timeout=45).run()
good(at,'Initial page')
assert any(x.label=='LCOW 25ετίας' for x in at.metric)
at.selectbox(key='c_use').set_value('other').run();good(at,'Nonpotable mode')
at.multiselect(key='uses').set_value(['Άρδευση']).run();good(at,'Irrigation mode')
at.selectbox(key='c_tank_type').set_value('plastic_above').run();good(at,'Aboveground tank')
at.multiselect(key='quality_problems').set_value(['Νιτρικά']).run();good(at,'Quote-only add-on selection')
assert any('τεκμηριωμένη οικιακή' in x.value for x in at.warning)
at.multiselect(key='quality_problems').set_value([]).run();good(at,'Remove problem')
at.button[ next(i for i,b in enumerate(at.button) if b.label=='Υπολογισμός σεναρίων') ].click().run();good(at,'Economic optimization')
assert any(x.label=='Ελάχιστο υπολογισμένο LCOW' for x in at.metric)
at.radio[0].set_value('2 — Γεωγραφική / ιστορική').run();good(at,'Historical method')
at.radio[ next(i for i,b in enumerate(at.radio) if b.label=='Πηγή βροχής') ].set_value('Δοκιμαστικό CSV').run();good(at,'Historical dataset')
assert any(x.label=='LCOW 50ετίας' for x in at.metric)
