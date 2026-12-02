import os
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 20)
A = r"pet_assets\stand_%s.png"
items = [("normal", "平常"), ("happy", "开心"), ("blush", "脸红"),
         ("sleepy", "困倦"), ("drowsy", "打瞌睡"), ("bored", "无聊"),
         ("speechless", "无语"), ("surprised", "惊讶"), ("angry", "生气")]
BOX = (40, 40, 600, 720)
S = 0.62
tiles = []
for n, cn in items:
    im = Image.open(A % n).convert("RGBA").crop(BOX)
    im = im.resize((int(im.width*S), int(im.height*S)), Image.LANCZOS)
    bg = Image.new("RGBA", im.size, (250, 250, 252, 255)); bg.alpha_composite(im)
    tiles.append((cn, bg))
w, h = tiles[0][1].size
cols, rows = 3, 3
pad, top = 10, 34
W = pad + (w + pad) * cols
H = pad + (h + top + pad) * rows
out = Image.new("RGB", (W, H), (255, 255, 255)); d = ImageDraw.Draw(out)
for i, (cn, t) in enumerate(tiles):
    cx = pad + (i % cols) * (w + pad)
    cy = pad + (i // cols) * (h + top + pad)
    out.paste(t.convert("RGB"), (cx, cy + top))
    d.text((cx + 4, cy + 7), cn, fill=(25, 25, 30), font=F)
out.save(r"tools\shots\_expr_all.png")
print("all", out.size)

group = [("sleepy", "困倦"), ("drowsy", "打瞌睡"), ("bored", "无聊"), ("speechless", "无语")]
GB = (60, 90, 580, 430)
ts = []
for n, cn in group:
    im = Image.open(A % n).convert("RGBA").crop(GB)
    ts.append((cn, im))
w2, h2 = ts[0][1].size
W2 = pad + (w2 + pad) * len(ts)
H2 = h2 + top + pad
out2 = Image.new("RGB", (W2, H2), (255, 255, 255)); d2 = ImageDraw.Draw(out2)
for i, (cn, t) in enumerate(ts):
    cx = pad + i * (w2 + pad)
    bg = Image.new("RGBA", t.size, (250, 250, 252, 255)); bg.alpha_composite(t)
    out2.paste(bg.convert("RGB"), (cx, top))
    d2.text((cx + 4, 7), cn, fill=(25, 25, 30), font=F)
out2.save(r"tools\shots\_expr_similar4.png")
print("group", out2.size)
