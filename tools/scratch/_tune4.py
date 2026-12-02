src = open('action_fx.py', encoding='utf-8').read()
src = src.replace("g.setColorAt(0.00, _stop(_mix(base_c, dark_c, 0.34 + lit * 0.5), a_full))",
                  "g.setColorAt(0.00, _stop(_mix(_mix(base_c, QColor('#FFFDF4'), 0.22), dark_c, 0.22 + lit * 0.4), a_full))")
src = src.replace("g.setColorAt(0.45, _stop(_mix(base_c, dark_c, 0.10 + lit * 0.6), a_full))",
                  "g.setColorAt(0.45, _stop(_mix(_mix(base_c, QColor('#FFFDF4'), 0.30), dark_c, lit * 0.45), a_full))")
src = src.replace("g.setColorAt(0.86, _stop(_mix(base_c, QColor('#FFFAEE'), 0.14 - lit * 0.12), a_full))",
                  "g.setColorAt(0.86, _stop(_mix(base_c, QColor('#FFFDF6'), 0.44 - lit * 0.10), a_full))")
src = src.replace("g.setColorAt(1.00, _stop(_mix(base_c, QColor('#FFFAEE'), 0.26 - lit * 0.16), a_full))",
                  "g.setColorAt(1.00, _stop(_mix(base_c, QColor('#FFFDF6'), 0.58 - lit * 0.14), a_full))")
src = src.replace("    p.translate(1.3, 1.6)\n    p.setPen(Qt.NoPen)\n    p.setBrush(_color('#403C49', int((54 + 66 * abs(math.sin(theta))) * fade * env)))",
                  "    p.translate(1.9, 2.4)\n    p.setPen(Qt.NoPen)\n    p.setBrush(_color('#3E3A45', int((70 + 90 * abs(math.sin(theta))) * fade * env)))")
open('action_fx.py', 'w', encoding='utf-8').write(src)
print('ok')
