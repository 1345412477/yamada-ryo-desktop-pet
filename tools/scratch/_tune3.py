src = open('action_fx.py', encoding='utf-8').read()
src = src.replace("        hinge=0.469, band=(0.5420, 0.6650), mask=((0.505, 0.600, 0.640, 0.700),),",
                  "        hinge=0.469, band=(0.5470, 0.6620), mask=((0.505, 0.600, 0.640, 0.700),),")
src = src.replace("    clip = paper.translated(0.0, -H * 0.10)",
                  "    clip = paper.translated(0.0, -H * 0.02)")
src = src.replace("g.setColorAt(0.86, _stop(_mix(base_c, QColor('#FFF8E8'), 0.30 - lit * 0.25), a_full))",
                  "g.setColorAt(0.86, _stop(_mix(base_c, QColor('#FFFAEE'), 0.14 - lit * 0.12), a_full))")
src = src.replace("g.setColorAt(1.00, _stop(_mix(base_c, QColor('#FFF8E8'), 0.46 - lit * 0.30), a_full))",
                  "g.setColorAt(1.00, _stop(_mix(base_c, QColor('#FFFAEE'), 0.26 - lit * 0.16), a_full))")
open('action_fx.py', 'w', encoding='utf-8').write(src)
print('ok')
