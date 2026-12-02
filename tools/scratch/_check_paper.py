# -*- coding: utf-8 -*-
"""核对取样那块纸色。"""
import numpy as np
from PIL import Image
import action_fx

for outfit, f in (('stand', 'pet_assets/stand_read.png'),
                  ('stage', 'pet_assets/stage_stand_read.png'),
                  ('maid', 'pet_assets/maid_stand_read.png')):
    spec = action_fx.BOOK_SPEC[outfit]
    u0, v0, u1, v1 = spec['paper']
    im = Image.open(f).convert('RGB')
    W, H = im.size
    box = (int(u0 * W), int(v0 * H), int(u1 * W), int(v1 * H))
    a = np.asarray(im.crop(box)).reshape(-1, 3)
    print(outfit, 'box', box, 'mean rgb', tuple(int(x) for x in a.mean(axis=0)),
          'min', tuple(int(x) for x in a.min(axis=0)), 'max', tuple(int(x) for x in a.max(axis=0)))
