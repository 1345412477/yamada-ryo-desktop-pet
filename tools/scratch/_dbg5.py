import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage
import desktop_pet as dp, action_fx, time as _rt
class C:
    t=0.0
    def perf_counter(self): return self.t
clk=C(); dp.time=clk; clk.time=_rt.time
app=QApplication(sys.argv); pet=dp.Pet(); pet.setAttribute(Qt.WA_DontShowOnScreen, True); pet.show(); app.processEvents()
pet.outfit='school'; clk.t=0.0; pet.dock('left'); pet._pk_duck_at=1e18
n=[0]
orig=action_fx.peek_spark
def spy(p,t,env,rect,edge):
    n[0]+=1
    return orig(p,t,env,rect,edge)
action_fx.peek_spark=spy
for i in range(40):
    clk.t=i/60.0; pet.grab()
print('slide done, amt', round(pet._pk_amt,3), 'spark calls', n[0])
pet._pk_hover_test = lambda now: True
for i in range(30):
    clk.t=1.7+i/60.0; last=pet.grab()
print('hover hv', round(pet._pk_hv,3), 'spark calls', n[0])
last.toImage().save('_hover_frame.png')
print('saved')
