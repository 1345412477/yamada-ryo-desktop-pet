src = open('action_fx.py', encoding='utf-8').read()
src = src.replace("    clip = paper\n", "    clip = paper.translated(0.0, 0.0 if band else -0.55 * H)   # 书口只有窄窄一条时，让纸角探出书沿一点\n")
open('action_fx.py', 'w', encoding='utf-8').write(src)
print('ok')
