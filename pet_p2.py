# -*- coding: utf-8 -*-
"""桌宠 P2：网格变形（P1+）。

P1 的摆动是"逐行横移"——只能错切，发梢永远是横着走，看着像纸片在平移。
P2 换成一张 480x720 的顶点位移场，用双线性反向采样重采样整张图：
位移场在 x 和 y 上都有分量，所以发梢被甩起来时会往斜上方飘、裙角会翻，
是真的"弯"，不是"错切"。

位移场来自权重图（预先算好，float32）：
  hair_w  : 头顶 1 → 脖子 0，并把脸部区域压到 0.15，保证五官不被扯变形
  skirt_w : 腰 0 → 裙底 1
所以接缝（脖子、腰）位移恒为 0，不可能撕开。

顺带修掉 P1 的眨眼 bug：侧面/背面也贴正面眼睛。
现在按视角选贴片：正面用正面闭眼、侧面用侧面闭眼（镜像侧翻过来）、背面不眨眼。

    python pet_p2.py            # 开窗玩
    python pet_p2.py --gif      # 导演示 GIF
"""
import os
import sys
import math
import random
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import cv2
from PyQt5.QtCore import Qt, QTimer, QPoint
from PyQt5.QtGui import QImage, QPainter, QColor, QFont
from PyQt5.QtWidgets import QApplication, QWidget

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, 'pet_assets')

NAT_W, NAT_H = 640, 960
WS, HS = 480, 720
FPS = 30

OUTFITS = [('school', 'stand'), ('maid', 'maid_stand'), ('stage', 'stage_stand')]
OUTFIT_NAME = {'school': '校服', 'maid': '女仆装', 'stage': '演出服'}

SQUEEZE_MIN = 0.60
HAIR_MAX = 15.0
SKIRT_MAX = 11.0
NECK_MIN, NECK_MAX = 0.34, 0.54

# 闭眼贴片（原图 640x960 坐标），按视角分开。
# 这只是个"搜索框"——真正的 mask 由睁/闭两图逐像素差分算出来，
# 所以框比眼睛略大一点没关系，框里的头发、脸不会被贴上去。
EYE_BOX = {
    0: (140, 272, 424, 404),   # 正面：两只眼
    1: (169, 287, 300, 410),   # 侧面：一只眼（新侧立绘）
    3: (169, 287, 300, 410),   # 镜像侧：同一块，贴的时候左右翻
}
EYE_FILE = {
    0: 'maid_eyes_closed.png',
    1: 'maid_eyes_closed_side.png',
    3: 'maid_eyes_closed_side.png',
}


def load_rgba(prefix, kind):
    p = os.path.join(ASSETS, '%s_%s.png' % (prefix, kind))
    im = Image.open(p).convert('RGBA').resize((WS, HS), Image.LANCZOS)
    return np.asarray(im, dtype=np.uint8).copy()


def find_neck(a):
    mass = (a[:, :, 3] > 128).sum(axis=1)
    lo, hi = int(HS * NECK_MIN), int(HS * NECK_MAX)
    seg = mass[lo:hi]
    if not len(seg):
        return int(HS * 0.45)
    return lo + int(np.argmin(seg))


# ---------------------------------------------------------------- 双线性反向采样
def bilinear_warp(arr, dx, dy):
    """arr: HxWx4 uint8；dx/dy: HxW float32 位移场（正 = 像素往右/下走）

    用 OpenCV 的 remap 做双线性反向采样：720x480 四通道一次 0.86ms。
    走过的弯路：纯 numpy flat gather 54ms/帧；scipy map_coordinates（1.18）
    单通道就要 15ms，四通道 60ms。这台机器上只有 cv2 能实时。
    """
    h, w = arr.shape[:2]
    ys, xs = _GRID
    map_x = (xs - dx).astype(np.float32)
    map_y = (ys - dy).astype(np.float32)
    return cv2.remap(arr, map_x, map_y,
                     interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


_YS, _XS = np.mgrid[0:HS, 0:WS]
_GRID = (_YS.astype(np.float32), _XS.astype(np.float32))
_YS_F = _YS.astype(np.float32)


class Model:
    def __init__(self, prefix):
        front = load_rgba(prefix, 'normal')
        side = load_rgba(prefix, 'side')
        back = load_rgba(prefix, 'back')
        self.views = [front, side, back, side[:, ::-1].copy()]
        self.neck = find_neck(front)
        rows = np.where((front[:, :, 3] > 128).any(axis=1))[0]
        self.top = int(rows[0]) if len(rows) else 0
        self.bottom = int(rows[-1]) if len(rows) else HS - 1
        span = max(1.0, float(self.neck - self.top))
        self.waist = self.neck + int((self.bottom - self.neck) * 0.44)

        ys = _YS.astype(np.float32)
        xs = _XS.astype(np.float32)

        # 头发权重：上大下零
        wy = np.clip((self.neck - ys) / span, 0.0, 1.0) ** 1.45
        wy[ys >= self.neck] = 0.0
        # 脸部保护：脸那一段的中间区域压到 0.15，否则五官会被扯歪
        dist = np.abs(xs - WS / 2.0) / (WS / 2.0)
        band = ((ys > self.top + 0.40 * span) & (ys < self.neck)).astype(np.float32)
        face = np.clip((0.52 - dist) / 0.22, 0.0, 1.0)
        protect = 1.0 - 0.85 * band * face
        self.hair_w = (wy * protect).astype(np.float32)

        # 裙摆权重：腰零裙底 1
        ws = np.clip((ys - self.waist) / max(1.0, self.bottom - self.waist), 0.0, 1.0) ** 1.15
        ws[ys < self.waist] = 0.0
        self.skirt_w = np.broadcast_to(ws, (HS, WS)).astype(np.float32)

        # 半分辨率的权重场：位移场本身很平滑，在半尺寸上算完再放大，
        # 每帧省掉 4 次全图乘加（约 6ms）
        self.hw_half = cv2.resize(self.hair_w, (WS // 2, HS // 2), interpolation=cv2.INTER_AREA)
        self.sw_half = cv2.resize(self.skirt_w, (WS // 2, HS // 2), interpolation=cv2.INTER_AREA)

    def eye_patch(self, idx):
        """返回 (闭眼贴片, mask, 左上角坐标)，坐标已是 480x720 工作尺寸。

        mask 不用整块矩形：把闭眼图和当前视角的睁眼图在框内做差分，
        只有真的改了的像素（眼皮、睫毛、眼角）才参与合成。这样框里
        那些头发、描边不会被整块搬过来 —— 之前侧面贴片左缘一道白条
        就是这么来的。
        """
        f = EYE_FILE.get(idx)
        if not f:
            return None, None, None
        p = os.path.join(ASSETS, f)
        if not os.path.exists(p):
            return None, None, None

        box = EYE_BOX[idx]
        bx = int(box[0] * WS / NAT_W)
        by = int(box[1] * HS / NAT_H)
        bw = int(box[2] * WS / NAT_W)
        bh = int(box[3] * HS / NAT_H)

        im = Image.open(p).convert('RGBA').resize((WS, HS), Image.LANCZOS)
        # 先在原图坐标里裁眼睛，再翻。反过来（先翻整图再裁同一个框）
        # 框会落到后脑勺上——这是之前镜像侧不眨眼的元凶。
        full = np.asarray(im)
        patch = full[by:by + bh, bx:bx + bw].copy()
        px = bx
        if idx == 3:
            patch = patch[:, ::-1].copy()
            px = WS - (bx + bw)

        base = self.views[idx][by:by + bh, px:px + bw]
        d = np.abs(patch[:, :, :3].astype(np.int16) - base[:, :, :3].astype(np.int16)).max(axis=2)
        m = (d > 10).astype(np.uint8)
        # 膨胀 3px 兜住 1px 描边差的漏边，再羽化，接缝才不生硬
        m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=3)
        m = cv2.GaussianBlur(m.astype(np.float32), (5, 5), 1.4)
        return patch, m, (px, by)


class Stage:
    def __init__(self):
        self.models = {}
        self.outfit = 'maid'
        self.yaw = 0.0
        self.yaw_v = 0.0
        self.sway = 0.0
        self.sway_v = 0.0
        self.hair = 0.0
        self.hair_v = 0.0
        self.skirt = 0.0
        self.skirt_v = 0.0
        self.t = 0.0
        self.next_blink = 2.0
        self.blink_t = -1.0
        self._patch = {}
        # 额外的动作参数（默认全 0，不影响待机）
        self.tilt = 0.0        # 歪头：越靠头顶横向偏移越大，1.0 ≈ 头顶偏 45° 的量级
        self.headshift = 0.0   # 探头：头部整体左右平移（像素）
        self.wind = 0.0        # 风：直接加到头发/裙摆位移上
        self.jump = 0.0        # 上下腾空（像素，负值向上）

    def model(self):
        m = self.models.get(self.outfit)
        if m is None:
            m = Model(dict(OUTFITS)[self.outfit])
            self.models[self.outfit] = m
        return m

    def drag(self, dx, dy, dt):
        turn = dx * 0.62
        self.yaw = (self.yaw + turn) % 360.0
        if dt > 0:
            self.yaw_v = 0.65 * self.yaw_v + 0.35 * (turn / dt)
        self.sway_v += -dx * 0.55
        self.hair_v += -dx * 1.05
        self.skirt_v += -dx * 0.42

    def poke_ear(self, k=1.0):
        self.hair_v += 210.0 * k * random.choice([-1, 1])

    def poke_sway(self, k=1.0):
        self.sway_v += 26.0 * k * random.choice([-1, 1])

    def step(self, dt):
        dt = min(dt, 0.05)
        self.t += dt
        if abs(self.yaw_v) > 0.01:
            self.yaw = (self.yaw + self.yaw_v * dt) % 360.0
            self.yaw_v *= 0.90 ** (dt * 60.0)
        else:
            self.yaw_v = 0.0

        self.sway_v += (-self.sway * 46.0 - self.sway_v * 8.4) * dt
        self.sway += self.sway_v * dt
        self.sway = max(-9.0, min(9.0, self.sway))

        def spring(val, vel, target, k, c, lo, hi):
            vel += ((target - val) * k - vel * c) * dt
            val += vel * dt
            return max(lo, min(hi, val)), vel

        tgt = max(-HAIR_MAX, min(HAIR_MAX, -self.sway * 1.9 + self.yaw_v * 2.6))
        self.hair, self.hair_v = spring(self.hair, self.hair_v, tgt, 120.0, 13.0,
                                        -HAIR_MAX, HAIR_MAX)
        tgt = max(-SKIRT_MAX, min(SKIRT_MAX, -self.sway * 1.3))
        self.skirt, self.skirt_v = spring(self.skirt, self.skirt_v, tgt, 78.0, 10.0,
                                          -SKIRT_MAX, SKIRT_MAX)

        if self.blink_t < 0 and self.t >= self.next_blink:
            self.blink_t = 0.0
        if self.blink_t >= 0:
            self.blink_t += dt
            if self.blink_t > 0.15:
                self.blink_t = -1.0
                self.next_blink = self.t + random.uniform(2.6, 6.2)

    def pick(self):
        a = self.yaw % 360.0
        idx = int((a + 45.0) // 90.0) % 4
        off = a - idx * 90.0
        if off > 180.0:
            off -= 360.0
        return idx, off

    def squash(self):
        idx, off = self.pick()
        return idx, off, max(SQUEEZE_MIN, math.cos(math.radians(abs(off))) ** 0.90)

    def frame(self):
        m = self.model()
        idx, off, sx = self.squash()
        arr = m.views[idx]

        h = self.hair + self.wind * 0.9
        s = self.skirt + self.wind * 0.25
        dx_h = h * m.hw_half + s * m.sw_half
        dy_h = -0.36 * np.abs(dx_h)
        dx = cv2.resize(dx_h, (WS, HS), interpolation=cv2.INTER_LINEAR)
        dy = cv2.resize(dy_h, (WS, HS), interpolation=cv2.INTER_LINEAR)

        # 歪头 / 探头：只作用于脖子以上，脖子处权重归零，不会把肩膀扯开
        if self.tilt or self.headshift:
            w = np.clip((m.neck - _YS_F) / max(1.0, m.neck - m.top), 0.0, 1.0)
            dx = dx + w * (self.tilt * (m.neck - _YS_F) + self.headshift)
        out = bilinear_warp(arr, dx, dy)

        # 眨眼：只在这个视角有贴片时才贴（背面没有脸，直接跳过）
        if self.blink_t >= 0 and 0.015 <= self.blink_t <= 0.115:
            key = (self.outfit, idx)
            if key not in self._patch:
                self._patch[key] = m.eye_patch(idx)
            patch, mask, pos = self._patch[key]
            if patch is not None:
                bx, by = pos
                ph, pw = patch.shape[:2]
                cy = min(HS - 1, by + ph // 2)
                cx = min(WS - 1, bx + pw // 2)
                ox = int(round(float(dx[cy, cx])))
                oy = int(round(float(dy[cy, cx])))
                x0 = bx + ox
                y0 = by + oy
                x1 = min(WS, x0 + pw)
                y1 = min(HS, y0 + ph)
                w = x1 - x0
                hh = y1 - y0
                if w > 2 and hh > 2:
                    base = out[y0:y1, x0:x1].astype(np.float32)
                    a = mask[:hh, :w][:, :, None]
                    out[y0:y1, x0:x1] = (base * (1 - a) + patch[:hh, :w].astype(np.float32) * a).astype(np.uint8)
        return out, sx


def to_qimage(arr):
    h, w = arr.shape[:2]
    return QImage(arr.data, w, h, 4 * w, QImage.Format_RGBA8888)


class Pet(QWidget):
    def __init__(self):
        super().__init__()
        self.stage = Stage()
        self.out_scale = 0.88
        self.show_hud = True
        self.drag_left = False
        self.drag_right = False
        self.last = QPoint()
        self._keep = None
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint)
        self.setWindowTitle('桌宠 P2 · 网格变形')
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.resize(*self.win_size())
        self.move(1330, 300)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.animate)
        self.timer.start(1000 // FPS)
        self.last_t = time.time()
        self.next_idle = time.time() + 3.0

    def win_size(self):
        return int(WS * self.out_scale) + 20, int(HS * self.out_scale) + 26

    def animate(self):
        now = time.time()
        dt = min(0.05, now - self.last_t)
        self.last_t = now
        self.stage.step(dt)
        if now >= self.next_idle:
            if random.random() < 0.55:
                self.stage.poke_ear(random.uniform(0.4, 1.0))
            else:
                self.stage.poke_sway(random.uniform(0.4, 0.8))
            self.next_idle = now + random.uniform(3.0, 8.0)
        self.update()

    def mousePressEvent(self, e):
        self.last = e.globalPos()
        if e.button() == Qt.LeftButton:
            self.drag_left = True
        elif e.button() == Qt.RightButton:
            self.drag_right = True

    def mouseMoveEvent(self, e):
        g = e.globalPos()
        d = g - self.last
        self.last = g
        if self.drag_left:
            self.stage.drag(d.x(), d.y(), 0.016)
            self.stage.poke_ear(0.5)
        elif self.drag_right:
            self.move(self.pos() + d)

    def mouseReleaseEvent(self, e):
        self.drag_left = False
        self.drag_right = False

    def mouseDoubleClickEvent(self, e):
        i = [k for k, _ in OUTFITS].index(self.stage.outfit)
        self.stage.outfit = OUTFITS[(i + 1) % len(OUTFITS)][0]

    def wheelEvent(self, e):
        step = 0.05 if e.angleDelta().y() > 0 else -0.05
        self.out_scale = max(0.45, min(1.05, self.out_scale + step))
        self.resize(*self.win_size())

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.close()
        elif e.key() == Qt.Key_H:
            self.show_hud = not self.show_hud
        elif e.key() == Qt.Key_Space:
            self.stage.poke_ear(1.2)

    def paintEvent(self, ev):
        arr, sx = self.stage.frame()
        self._keep = arr
        img = to_qimage(arr)
        sc = self.out_scale
        feet = self.height() - 16
        cx = self.width() / 2.0
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)

        breath = 1.0 + 0.006 * math.sin(self.stage.t * 2.0 * math.pi / 3.8)
        p.save()
        p.translate(cx, feet)
        p.rotate(-self.stage.sway * 0.55)
        p.scale(sc * sx, sc * breath)
        p.drawImage(QPoint(-WS // 2, -HS), img)
        p.restore()

        if self.show_hud:
            p.setFont(QFont('Microsoft YaHei', 8))
            p.setPen(QColor(40, 46, 58, 175))
            p.drawText(12, 20, 'P2 · %s · %.0f°' % (OUTFIT_NAME[self.stage.outfit], self.stage.yaw))
            p.setPen(QColor(40, 46, 58, 130))
            p.drawText(10, self.height() - 8, '左拖=转  右拖=挪  滚轮=缩放  双击=换装  空格=抖耳')
        p.end()


def render_pil(stage, scale=0.58):
    arr, sx = stage.frame()
    im = Image.fromarray(arr, 'RGBA')
    if abs(sx - 1.0) > 0.003:
        im = im.resize((max(2, int(im.width * sx)), im.height), Image.BILINEAR)
    W = int(WS * scale) + 20
    H = int(HS * scale) + 24
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    im2 = im.resize((max(2, int(im.width * scale)), max(2, int(im.height * scale))), Image.LANCZOS)
    rot = -stage.sway * 0.55
    if abs(rot) > 0.15:
        im2 = im2.rotate(rot, resample=Image.BICUBIC, expand=True)
    rise = int(round(getattr(stage, 'jump', 0.0) * scale))
    canvas.alpha_composite(im2, (int(W / 2 - im2.width / 2),
                                 int(H - 10 - im2.height + rise)))
    return canvas


def export_gif(path, outfit='maid', fps=22, scale=0.58):
    st = Stage()
    st.outfit = outfit
    frames = []
    dt = 1.0 / fps

    def push():
        im = render_pil(st, scale)
        bg = Image.new('RGBA', im.size, (238, 243, 249, 255))
        bg.alpha_composite(im)
        frames.append(bg.convert('RGB'))

    # 1) 正面待机：呼吸 + 眨眼 + 抖一下
    st.blink_t = -1.0
    st.next_blink = 0.5
    for i in range(52):
        if i == 20:
            st.poke_ear(1.0)
        if i == 36:
            st.poke_sway(0.7)
        st.step(dt)
        push()

    # 2) 转一圈
    for i in range(48):
        if 2 <= i < 42:
            st.drag(360.0 / 40.0 / 0.62, 0, dt)
        st.step(dt)
        push()

    # 3) 左右甩：看网格弯曲
    for k in range(3):
        for i in range(8):
            st.drag(12.0 if k % 2 == 0 else -12.0, 0, dt)
            st.step(dt)
            push()
    for i in range(12):
        st.step(dt)
        push()

    # 4) 回到正面
    for i in range(26):
        d = (360.0 - st.yaw) % 360.0
        st.drag(min(d, 9.0) / 0.62, 0, dt)
        st.step(dt)
        push()

    pal = frames[0].quantize(colors=180, method=Image.MEDIANCUT)
    qs = [f.quantize(palette=pal, dither=Image.FLOYDSTEINBERG) for f in frames]
    qs[0].save(path, save_all=True, append_images=qs[1:], duration=int(1000 / fps),
               loop=0, optimize=True, disposal=2)
    return path, len(frames)


if __name__ == '__main__':
    if '--gif' in sys.argv:
        p, n = export_gif(os.path.join(HERE, '_p2_demo.gif'))
        print(p, n, os.path.getsize(p))
    else:
        app = QApplication(sys.argv)
        w = Pet()
        w.show()
        sys.exit(app.exec_())


