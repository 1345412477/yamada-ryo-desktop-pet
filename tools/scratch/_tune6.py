src = open('action_fx.py', encoding='utf-8').read()
src = src.replace("        hh = H * (1.0 - 0.10 * min(1.0, abs(math.sin(phi))))",
                  "        hh = H * (1.0 - 0.55 * abs(math.sin(phi)))   # 纸立起来时竖向被透视压扁")
open('action_fx.py', 'w', encoding='utf-8').write(src)
print('ok')
