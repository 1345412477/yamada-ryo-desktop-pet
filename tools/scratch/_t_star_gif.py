import os
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 17)
D = r"E:\WorkBuddy\2026-11-19-09-50-35\tools\shots"
frames = []
for rep in range(2):
    for i in range(40):
        im = Image.open(os.path.join(D, "_fx_star", "%02d.png" % i)).convert("RGBA")
        im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)
        bg = Image.new("RGB", im.size, (248, 249, 251)); bg.paste(im, (0, 0), im)
        ImageDraw.Draw(bg).text((10, 8), "星星眼", fill=(40, 40, 48), font=F)
        frames.append(bg)
frames[0].save(os.path.join(D, "_star_demo.gif"), save_all=True, append_images=frames[1:], duration=55, loop=0)
print("gif", len(frames), frames[0].size)
