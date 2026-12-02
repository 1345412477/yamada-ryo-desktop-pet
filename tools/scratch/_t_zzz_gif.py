import os
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 17)
D = r"E:\WorkBuddy\2026-11-19-09-50-35\tools\shots"
BOX = (30, 30, 175, 190)
S = 3
frames = []
for i in range(40):
    im = Image.open(os.path.join(D, "_fx_sleepy", "%02d.png" % i)).convert("RGBA")
    c = im.crop(BOX).resize(((BOX[2]-BOX[0])*S, (BOX[3]-BOX[1])*S), Image.LANCZOS)
    bg = Image.new("RGB", c.size, (248, 249, 251)); bg.paste(c, (0, 0), c)
    ImageDraw.Draw(bg).text((8, 6), "困倦 · Zzz", fill=(40, 40, 48), font=F)
    frames.append(bg)
frames[0].save(os.path.join(D, "_zzz_demo.gif"), save_all=True, append_images=frames[1:], duration=60, loop=0)
print("gif", len(frames))
