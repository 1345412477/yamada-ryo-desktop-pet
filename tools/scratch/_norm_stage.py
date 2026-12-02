from PIL import Image
import numpy as np, json, glob, os, shutil
K = 911.0/940.0
bak = 'pet_assets/_bak_stage'
os.makedirs(bak, exist_ok=True)

def bbox(a):
    ys, xs = np.where(a[:, :, 3] > 8)
    return xs.min(), xs.max(), ys.min(), ys.max()

files = []
for f in sorted(glob.glob('pet_assets/stage_stand_*.png')):
    b = os.path.basename(f)
    if b.startswith('stage_stand_peek.') or b.startswith('stage_stand_pupil_'):
        continue
    files.append(f)
files += ['pet_assets/stage_sit_normal.png']
print(len(files), 'frames')

for f in files:
    im = Image.open(f).convert('RGBA')
    a = np.array(im)
    x0, x1, y0, y1 = bbox(a)
    px, py = (x0 + x1) / 2.0, y1
    shutil.copy2(f, os.path.join(bak, os.path.basename(f)))
    mat = (1.0/K, 0, px - px/K, 0, 1.0/K, py - py/K)
    out = im.transform(im.size, Image.AFFINE, mat, resample=Image.BICUBIC)
    na = np.array(out); o = na[:, :, 3]
    r = np.where(o > 8)[0]
    print(os.path.basename(f), 'h', y1-y0+1, '->', int(r[-1]-r[0]+1))
    out.save(f)

# 瞳孔贴片（18x23 这类）：同比例缩，坐标系不变
for f in sorted(glob.glob('pet_assets/stage_stand_pupil_*.png')):
    im = Image.open(f).convert('RGBA'); shutil.copy2(f, os.path.join(bak, os.path.basename(f)))
    im.resize((max(1,int(round(im.width*K))), max(1,int(round(im.height*K)))), Image.LANCZOS).save(f)

# eyes.json：stage_stand 的眼睛坐标用同一套变换（枢轴 320, 949 与 stand_normal 一致）
ej = 'pet_assets/eyes.json'
shutil.copy2(ej, os.path.join(bak, 'eyes.json'))
d = json.load(open(ej, encoding='utf-8'))
px, py = 320.0, 949.0
for e in d['stage_stand']['eyes']:
    for kk in ('cx', 'x'):
        e[kk] = round(px + (e[kk]-px)*K, 2) if kk == 'cx' else round(px + (e[kk]-px)*K)
    for kk in ('cy', 'y'):
        e[kk] = round(py + (e[kk]-py)*K, 2) if kk == 'cy' else round(py + (e[kk]-py)*K)
    for kk in ('rx', 'ry'):
        e[kk] = round(e[kk]*K, 2)
json.dump(d, open(ej, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('eyes ->', [(e['cx'], e['cy'], e['x'], e['y'], e['rx'], e['ry']) for e in d['stage_stand']['eyes']])
