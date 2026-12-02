"""底部趴边合影（2x 预览）：校服 / 女仆(新拳) / 演出服"""
from PIL import Image, ImageDraw, ImageFilter

SLOT = 300
ART_W = 262          # 渲染宽度（约 app 里 131px 的 2 倍）
CW = SLOT * 3
PAD_TOP = 46
TB = 56
CH = PAD_TOP + 330 + TB

try:
    from PIL import ImageFont
    F = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 20)
except Exception:
    F = None


def load(path):
    im = Image.open(path).convert('RGBA')
    bb = im.getchannel('A').point(lambda v: 255 if v > 16 else 0).getbbox()
    return im.crop(bb)


canvas = Image.new('RGB', (CW, CH), (226, 233, 243))
d = ImageDraw.Draw(canvas)
for y in range(0, CH - TB, 44):
    d.line([(0, y), (CW, y)], fill=(233, 239, 247))

shadow = Image.new('RGBA', (CW, CH), (0, 0, 0, 0))
ds = ImageDraw.Draw(shadow)

items = [('pet_assets/stand_peek.png', '校服'),
         ('peek_out/maid_bot_small_cut.png', '女仆装（拳头已收小）'),
         ('pet_assets/stage_stand_peek.png', '演出服')]
for i, (path, lab) in enumerate(items):
    im = load(path)
    k = ART_W / float(im.width)
    im = im.resize((ART_W, max(1, int(im.height * k))), Image.LANCZOS)
    px = i * SLOT + (SLOT - ART_W) // 2
    py = CH - TB - im.height
    ds.ellipse((px + 26, CH - TB - 12, px + ART_W - 26, CH - TB + 12), fill=(18, 24, 38, 105))
    canvas.paste(im, (px, py), im)
    d.text((i * SLOT + 34, 16), lab, fill=(92, 105, 126), font=F)

shadow = shadow.filter(ImageFilter.GaussianBlur(9))
canvas = Image.alpha_composite(canvas.convert('RGBA'), shadow)
d = ImageDraw.Draw(canvas)
d.rectangle((0, CH - TB, CW, CH), fill=(26, 32, 43))
d.line((0, CH - TB, CW, CH - TB), fill=(104, 118, 145), width=3)
canvas.convert('RGB').save('_bottom_maid_new.png')

# 女仆新旧对比
old = load('pet_assets/maid_stand_peek.png')
new = load('peek_out/maid_bot_small_cut.png')
panels = []
for im, lab in ((old, '旧：拳头偏大'), (new, '新：拳头收小')):
    k = 300.0 / im.width
    t = im.resize((300, int(im.height * k)), Image.LANCZOS)
    bg = Image.new('RGB', (330, t.height + 56), (238, 243, 250))
    bg.paste(t, (15, 44), t)
    ImageDraw.Draw(bg).text((15, 14), lab, fill=(88, 100, 120), font=F)
    panels.append(bg)
W = sum(p.width for p in panels) + 12
H = max(p.height for p in panels)
out = Image.new('RGB', (W, H), (238, 243, 250))
x = 0
for p in panels:
    out.paste(p, (x, 0)); x += p.width + 12
out.save('_bottom_maid_cmp.png')
print('ok', canvas.size, out.size)
