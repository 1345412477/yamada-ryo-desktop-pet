import os
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 18)
D = r"E:\WorkBuddy\2026-11-19-09-50-35\tools\shots"
def load(e, i):
    return Image.open(os.path.join(D, "_fx_" + e, "%02d.png" % i)).convert("RGBA")
frames = []
for e, label in (("speechless", "无语 · 汗滴"), ("sleepy", "困倦 · Zzz")):
    for i in range(40):
        im = load(e, i)
        im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)
        bg = Image.new("RGB", im.size, (248, 249, 251))
        bg.paste(im, (0, 0), im)
        ImageDraw.Draw(bg).text((10, 8), label, fill=(40, 40, 48), font=F)
        frames.append(bg)
frames[0].save(os.path.join(D, "_fx_demo.gif"), save_all=True, append_images=frames[1:], duration=45, loop=0)
print("gif", len(frames), frames[0].size)
# star 静态四格
tiles = []
for e, i, lab in (("star", 0, "星星眼 · 平常"), ("star", 0, "星星眼")):
    pass
im = load("star", 5).resize((400, 566), Image.LANCZOS)
bg = Image.new("RGB", im.size, (248, 249, 251)); bg.paste(im, (0, 0), im)
bg.save(os.path.join(D, "_star_shot.png"))
print("star shot", bg.size)
