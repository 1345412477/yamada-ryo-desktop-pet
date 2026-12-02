# -*- coding: utf-8 -*-
"""把用户给的参考图和当前生成结果放一起，三格对三格。"""
from PIL import Image

REF = r'C:\Users\Lenovo\AppData\Local\DoubaoWork\User Data\ClipboardTemp\46680732-a318-4a7b-9380-e06d02aec99d.png'
NEW = r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_stand_fix'
BOX = (185, 285, 425, 400)
S = 3

ref = Image.open(REF).convert('RGB')
# 参考图是三格拼的，按等宽切开取中间那张
cw = ref.width // 3
ref_cell = ref.crop((cw, 0, cw * 2, ref.height))
ref_cell = ref_cell.resize((ref_cell.width * S, ref_cell.height * S), Image.LANCZOS)

cells = []
for i in (1, 2, 3):
    im = Image.open('%s\\sit_blink_%d.png' % (NEW, i)).convert('RGB').crop(BOX)
    cells.append(im.resize((im.width * S, im.height * S), Image.LANCZOS))

w = max([ref_cell.width] + [c.width for c in cells])
h = ref_cell.height + sum(c.height for c in cells) + 10 * len(cells)
canvas = Image.new('RGB', (w, h), 'white')
y = 0
canvas.paste(ref_cell, (0, y)); y += ref_cell.height + 10
for c in cells:
    canvas.paste(c, (0, y)); y += c.height + 10
canvas.save(r'E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_confirm_blink.png')
print('saved', canvas.size)
