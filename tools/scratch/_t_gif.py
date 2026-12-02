import os, glob
from PIL import Image
ROOT = r"E:\WorkBuddy\2026-11-19-09-50-35"
for which in ["eat", "question"]:
    files = sorted(glob.glob(os.path.join(ROOT, r"tools\shots\_seq_%s\*.png" % which)))
    ims = []
    for f in files:
        im = Image.open(f).convert("RGB")
        im = im.resize((im.width*2, im.height*2), Image.LANCZOS)
        ims.append(im)
    out = os.path.join(ROOT, r"tools\shots\_anim_%s.gif" % which)
    ims[0].save(out, save_all=True, append_images=ims[1:], duration=40, loop=0, optimize=True)
    print(which, len(ims), os.path.getsize(out) // 1024, "KB")
