src = open('action_fx.py', encoding='utf-8').read()
src = src.replace("    clip = paper.translated(0.0, -0.75 * W)   # 纸立起来会越过书的上沿，得让它伸出去",
                  "    clip = paper.translated(0.0, -0.30 * W)   # 只让纸探出书沿一点点（再多就压到胸口了）")
open('action_fx.py', 'w', encoding='utf-8').write(src)
print('ok')
