import re
src = open('action_fx.py', encoding='utf-8').read()
src = src.replace("    bw = max(0.9, (right - left) * 0.26 * lift)",
                  "    bw = 1.2 + 1.5 * lift")
src = src.replace("int((26 + 62 * lift) * fade * env)", "int((18 + 46 * lift) * fade * env)")
open('action_fx.py', 'w', encoding='utf-8').write(src)
print('ok')
