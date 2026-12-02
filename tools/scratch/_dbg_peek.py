import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage
import desktop_pet as dp, time as _rt
class C:
    t=0.0
    def perf_counter(self): return self.t
clk=C(); dp.time=clk; clk.time=_rt.time
app=QApplication(sys.argv); pet=dp.Pet(); pet.setAttribute(Qt.WA_DontShowOnScreen, True); pet.show(); app.processEvents()
pet.outfit='school'
clk.t=0.0; pet.dock('left'); pet._pk_duck_at=1e18
for t in (0.0,0.06,0.12,0.2,0.3,0.6,1.2):
    clk.t=t
    im=pet.grab().toImage()
    print(t, 'node', pet._pk_node, 'amt', round(pet._pk_amt,3), 'win', pet.width(), pet.height(), 'grab', im.width(), im.height())
print('pm', pet.edge_peek['school']['left'][0].size())
