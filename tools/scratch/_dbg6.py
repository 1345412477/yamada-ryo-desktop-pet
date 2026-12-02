import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
import desktop_pet as dp, time as _rt
class C:
    t=0.0
    def perf_counter(self): return self.t
clk=C(); dp.time=clk; clk.time=_rt.time
app=QApplication(sys.argv); pet=dp.Pet(); pet.setAttribute(Qt.WA_DontShowOnScreen, True); pet.show(); app.processEvents()
pet.outfit='school'; clk.t=0.0; pet.dock('left'); pet._pk_duck_at=1e18
for i in range(40):
    clk.t=i/60.0; pet.grab()
pet._pk_hover_test = lambda now: True
print('patched?', pet._peek_hover_test)
for i in range(6):
    clk.t = 1.7 + i/60.0
    a, h = pet._peek_drive(clk.t)
    print(i, 'amt', round(a,3), 'hv', round(h,4), 'last', round(pet._pk_last,4), 'hover', pet._pk_hover)
