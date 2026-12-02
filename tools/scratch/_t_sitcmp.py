from PIL import Image, ImageDraw
names = [r"pet_assets\sit_normal.png", r"pet_assets\_orig\sit_blink_3_ghost.png",
         r"pet_assets\_orig\sit_blink_2_ghost.png", r"pet_assets\_orig\sit_blink_1_ghost.png"]
box = (150, 240, 470, 420)
S = 4
W, H = (box[2]-box[0])*S, (box[3]-box[1])*S
out = Image.new("RGB", (W*4+30, H), (255,255,255))
for i, p in enumerate(names):
    im = Image.open(p).convert("RGBA").crop(box).resize((W,H), Image.LANCZOS).convert("RGB")
    d = ImageDraw.Draw(im)
    d.text((4,4), p.split("\\")[-1], fill=(200,0,0))
    for y in range(240, 420, 20):
        yy = (y-240)*S
        d.line([(0,yy),(W,yy)], fill=(255,200,200), width=1)
    out.paste(im, (i*(W+10), 0))
out.save(r"tools\shots\_sit_orig_cmp.png")
print("ok", out.size)
