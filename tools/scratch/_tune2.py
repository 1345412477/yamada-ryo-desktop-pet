src = open('action_fx.py', encoding='utf-8').read()
src = src.replace("    sw = (2.4 + 7.6 * lift) * min(1.0, (right - left) / 26.0)",
                  "    sw = (0.14 + 0.62 * lift) * (right - left)")
src = src.replace("int((18 + 46 * lift) * fade * env)", "int((12 + 56 * lift) * fade * env)")
open('action_fx.py', 'w', encoding='utf-8').write(src)
print('ok')
