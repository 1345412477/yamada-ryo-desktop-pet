import re, io
p = r"tools\scratch\_t_beg_grass.py"
s = open(p, encoding="utf-8").read()
s = s.replace("EDGE = (52, 92, 45, 255)", "OFF = -9\nEDGE = (52, 92, 45, 255)")
s = s.replace("    return [(px * SS, py * SS) for px, py in (left + right[::-1])]",
              "    return [((px + OFF) * SS, py * SS) for px, py in (left + right[::-1])]")
s = s.replace("pts.append(((x + nx * o) * SS, (y + ny * o) * SS))",
              "pts.append(((x + nx * o + OFF) * SS, (y + ny * o) * SS))")
open(p, "w", encoding="utf-8").write(s)
print("patched", s.count("OFF"))
