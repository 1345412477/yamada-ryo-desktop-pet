import os, glob
from PIL import Image
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
files = sorted(glob.glob(os.path.join(ROOT, r"tools\shots\_seq_beg\*.png")))
ims = []
for f in files:
    im = Image.open(f).convert("RGB")
    ims.append(im.resize((im.width*2, im.height*2), Image.LANCZOS))
out = os.path.join(ROOT, r"tools\shots\_anim_beg.gif")
ims[0].save(out, save_all=True, append_images=ims[1:], duration=40, loop=0, optimize=True)
print("gif", len(ims), os.path.getsize(out)//1024, "KB")
