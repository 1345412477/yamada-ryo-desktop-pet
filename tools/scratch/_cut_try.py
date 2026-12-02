"""试不同切行：拳线是否压到任务栏上沿"""
from PIL import Image, ImageDraw

CUTS = [860, 875, 890, 905, 918]
ART_W = 250
CW = ART_W * len(CUTS)
CH = 300 + 40
base = Image.open('peek_out/maid_bot_small_matte.png').convert('RGBA')

out = Image.new('RGB', (CW, CH), (229, 235, 244))
d = ImageDraw.Draw(out)
for i, cut in enumerate(CUTS):
    t = base.crop((0, 0, base.width, cut))
    bb = t.getchannel('A').point(lambda v: 255 if v > 16 else 0).getbbox()
    t = t.crop(bb)
    k = ART_W / t.width
    t = t.resize((ART_W, int(t.height * k)), Image.LANCZOS)
    out.paste(t, (i * ART_W, CH - 40 - t.height), t)
    d.text((i * ART_W + 8, 8), 'y=%d' % cut, fill=(80, 92, 112))
d.rectangle((0, CH - 40, CW, CH), fill=(26, 32, 43))
out.save('_cut_try.png')
print('ok')
