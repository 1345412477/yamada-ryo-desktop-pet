import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
import desktop_pet as dp, time as _rt
class C:
    t=0.0
    def perf_counter(self): return self.t
clk=C(); dp.time=clk; clk.time=_rt.time
app=QApplication(sys.argv); pet=dp.Pet(); pet.setAttribute(Qt.WA_DontShowOnScreen, True); pet.show(); app.processEvents()
s=app.primaryScreen().availableGeometry(); print('screen', s)
for y_top in (20, 300, 600, 1000, 1400):
    pet.edge=None; pet._pk_amt=0.0
    pet.move(int(s.left()+6), y_top); pet.dock('left')
    h=pet.edge_peek['school']['left'][0].height()
    print('drop top', y_top, '-> win top', pet.y(), 'art global y', pet.y()+(283-h)//2, '..', pet.y()+(283-h)//2+h)
pet.edge='left'; pet._pk_amt=1.0; pet.undock(); print('after undock y', pet.y())
