import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
import desktop_pet as dp, time as _rt
class C:
    t=0.0
    def perf_counter(self): return self.t
clk=C(); dp.time=clk; clk.time=_rt.time
app=QApplication(sys.argv); pet=dp.Pet(); pet.setAttribute(Qt.WA_DontShowOnScreen, True); pet.show(); app.processEvents()
for outfit in ('school','maid','stage'):
    pet.outfit=outfit
    for edge in ('bottom','left','right'):
        clk.t += 1.0
        pet.dock(edge)
        for i in range(6):
            clk.t += 1/60.0
            im=pet.grab()
        print(outfit, edge, 'node', pet._pk_node, 'ok', im.width(), im.height())
        pet.undock()
        clk.t += 0.2
print('all dock paths ok')
