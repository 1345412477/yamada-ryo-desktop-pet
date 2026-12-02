from PIL import Image
import os
ref = Image.open(r"tools\shots\_user_ref_big.png").convert("RGB")
mid = ref.crop((ref.width//3, 0, ref.width*2//3, ref.height)).resize((720, 209), Image.LANCZOS)

sit1 = Image.open(r"tools\shots\_stand_fix\sit_blink_1.png").convert("RGBA")
stand1 = Image.open(r"tools\shots\_stand_fix\stand_blink_1.png").convert("RGBA")

def eyes(img, top):
    return img.crop((185, top, 425, top+115)).resize((720, 345), Image.LANCZOS)

canvas = Image.new("RGB", (720, 209+345*2+30), (255,255,255))
canvas.paste(mid, (0,0))
canvas.paste(eyes(sit1, 285).convert("RGB"), (0, 219))
canvas.paste(eyes(stand1, 307).convert("RGB"), (0, 574))
out = r"tools\shots\_confirm_clean.png"
canvas.save(out)
print("saved", canvas.size, out)

# 给用户当作 PS 底图的单帧
sit1.save(r"tools\shots\_to_edit_sit_blink.png")
print("saved base", sit1.size)
