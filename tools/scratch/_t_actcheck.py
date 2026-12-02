import os, re
src = open("desktop_pet.py", encoding="utf-8").read()
m = re.search(r"ACTION_FRAMES = \{(.*?)\n\}", src, re.S)
block = m.group(1)
names = re.findall(r"'([a-z_]+)':\s*\(([^)]*)\)", block)
for act, fl in names:
    frames = [x.strip().strip("'\"") for x in fl.split(",")]
    for f in frames:
        p = os.path.join("pet_assets", "stand_%s.png" % f)
        print(act, f, os.path.exists(p))
