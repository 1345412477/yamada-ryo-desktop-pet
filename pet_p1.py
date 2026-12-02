# -*- coding: utf-8 -*-
"""桌宠 P1：转台 + 分层摆动 + 眨眼。

P0 是"纸片转台"（三视图 + 横向压缩 + 整图晃动）。
P1 在同一套立绘上加了四层动作，全部是参数化的、无新增美术：

  1. 呼吸   ：纵向 scale 1±0.6%，脚尖为支点
  2. 重心   ：绕脚底的二阶弹簧倾斜（拖拽喂速度）
  3. 摆动   ：头发 / 猫耳 / 裙摆各自一条弹簧，按行横向位移
              —— 根部权重 0、越往外越大，所以接缝处位移恒为 0，绝不撕裂
  4. 眨眼   ：一张闭眼贴片，软边覆盖，约 3~6s 一次

    python pet_p1.py            # 开窗玩
    python pet_p1.py --gif      # 导出演示 GIF
"""
import os
import sys
import math
import random
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from PyQt5.QtCore import Qt, QTimer, QPoint
from PyQt5.QtGui import QImage, QPainter, QColor, QFont, QPixmap
from PyQt5.QtWidgets import QApplication, QWidget

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, 'pet_assets')

NAT_W, NAT_H = 640, 960
WS, HS = 480, 720
FPS = 30

OUTFITS = [('school', 'stand'), ('maid', 'maid_stand'), ('stage', 'stage_stand')]
OUTFIT_NAME = {'school': '校服', 'maid': '女仆装', 'stage': '演出服'}

SQUEEZE_MIN = 0.60
HAIR_MAX = 16.0
EAR_MAX = 26.0
SKIRT_MAX = 13.0
NECK_MIN, NECK_MAX = 0.34, 0.54

# 闭眼贴片在原图（640x960）上的位置
EYE_BOX = (150, 288, 412, 394)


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


class Model:
    """一套服装：四个转台角度 + 三条摆动的权重曲线。"""

    def __init__(self, prefix):
        front = load_rgba(prefix, 'normal')
        side = load_rgba(prefix, 'side')
        back = load_rgba(prefix, 'back')
        self.views = [front, side, back, side[:, ::-1].copy()]
        self.neck = find_neck(front)
        rows = np.where((front[:, :, 3] > 128).any(axis=1))[0]
        self.top = int(rows[0]) if len(rows) else 0
        self.bottom = int(rows[-1]) if len(rows) else HS - 1

        ys = np.arange(HS, dtype=np.float32)
        span = max(1.0, float(self.neck - self.top))
        self.hair_w = np.clip((self.neck - ys) / span, 0.0, 1.0) ** 1.5
        self.hair_w[ys >= self.neck] = 0.0

        # 猫耳：只在头顶那一小段生效，根部为 0
        ear_top = self.top
        ear_bot = self.top + int(span * 0.62)
        self.ear_w = np.zeros(HS, dtype=np.float32)
        seg = (ys >= ear_top) & (ys < ear_bot)
        self.ear_w[seg] = ((ear_bot - ys[seg]) / max(1.0, ear_bot - ear_top)) ** 1.1

        # 裙摆：腰以下
        waist = self.neck + int((self.bottom - self.neck) * 0.42)
        self.waist = waist
        self.skirt_w = np.zeros(HS, dtype=np.float32)
        seg = ys >= waist
        self.skirt_w[seg] = ((ys[seg] - waist) / max(1.0, self.bottom - waist)) ** 1.2


def shear(arr, shifts):
    """按行横向位移（正=右移）。一次 take_along_axis 搞定，不逐行 roll。"""
    q = np.rint(shifts).astype(np.int32)
    if not q.any():
        return arr.copy()
    w = arr.shape[1]
    idx = (np.arange(w, dtype=np.int32)[None, :] - q[:, None]) % w
    return np.take_along_axis(arr, np.repeat(idx[:, :, None], 4, axis=2), axis=1)


def load_eye_patch():
    p = os.path.join(ASSETS, 'maid_eyes_closed.png')
    if not os.path.exists(p):
        p = os.path.join(HERE, '_eyes_closed_640.png')
    if not os.path.exists(p):
        return None, None
    im = Image.open(p).convert('RGBA')
    box = tuple(int(v * WS / float(NAT_W)) if i % 2 == 0 else int(v * HS / float(NAT_H))
                for i, v in enumerate(EYE_BOX))
    patch = im.resize((WS, HS), Image.LANCZOS).crop(box)
    # 软边：四周 7px 羽化，避免眨眼时看到方块
    m = Image.new('L', patch.size, 255).filter(ImageFilter.GaussianBlur(2))
    return np.asarray(patch), np.asarray(m, dtype=np.float32) / 255.0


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
        self.ear = 0.0
        self.ear_v = 0.0
        self.skirt = 0.0
        self.skirt_v = 0.0
        self.t = 0.0
        self.next_blink = 2.0
        self.blink_t = -1.0
        self.eye_patch, self.eye_mask = load_eye_patch()
        self._cache = {}

    def model(self):
        m = self.models.get(self.outfit)
        if m is None:
            m = Model(dict(OUTFITS)[self.outfit])
            self.models[self.outfit] = m
        return m

    # ---------------- 输入
    def drag(self, dx, dy, dt):
        turn = dx * 0.62
        self.yaw = (self.yaw + turn) % 360.0
        if dt > 0:
            self.yaw_v = 0.65 * self.yaw_v + 0.35 * (turn / dt)
        self.sway_v += -dx * 0.55
        self.hair_v += -dx * 1.05
        self.skirt_v += -dx * 0.42

    def poke_ear(self, k=1.0):
        """抖猫耳：直接给头发弹簧一脚（耳根和头发是一体的，单开一层会撕开头顶）。"""
        self.hair_v += 210.0 * k * random.choice([-1, 1])

    def poke_sway(self, k=1.0):
        self.sway_v += 26.0 * k * random.choice([-1, 1])

    # ---------------- 每帧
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

        def spring(val, vel, target, k, c, lo, hi, dt):
            vel += ((target - val) * k - vel * c) * dt
            val += vel * dt
            return max(lo, min(hi, val)), vel

        tgt = max(-HAIR_MAX, min(HAIR_MAX, -self.sway * 1.9 + self.yaw_v * 2.6))
        self.hair, self.hair_v = spring(self.hair, self.hair_v, tgt, 120.0, 13.0,
                                        -HAIR_MAX, HAIR_MAX, dt)
        tgt = max(-SKIRT_MAX, min(SKIRT_MAX, -self.sway * 1.3))
        self.skirt, self.skirt_v = spring(self.skirt, self.skirt_v, tgt, 78.0, 10.0,
                                          -SKIRT_MAX, SKIRT_MAX, dt)

        # 眨眼
        if self.blink_t < 0 and self.t >= self.next_blink:
            self.blink_t = 0.0
        if self.blink_t >= 0:
            self.blink_t += dt
            if self.blink_t > 0.15:
                self.blink_t = -1.0
                self.next_blink = self.t + random.uniform(2.6, 6.2)

    # ---------------- 组装一帧
    def pick(self):
        a = self.yaw % 360.0
        idx = int((a + 45.0) // 90.0) % 4
        off = a - idx * 90.0
        if off > 180.0:
            off -= 360.0
        return idx, off

    def squash(self):
        idx, off = self.pick()
        sx = max(SQUEEZE_MIN, math.cos(math.radians(abs(off))) ** 0.90)
        return idx, off, sx

    def frame(self):
        m = self.model()
        idx, off, sx = self.squash()
        arr = m.views[idx]

        shifts = self.hair * m.hair_w + self.skirt * m.skirt_w
        out = shear(arr, shifts)

        # 眨眼
        if self.eye_patch is not None and self.blink_t >= 0:
            bt = self.blink_t
            k = 1.0 if 0.015 <= bt <= 0.115 else 0.0
            if k > 0.0:
                bx = int(EYE_BOX[0] * WS / NAT_W)
                by = int(EYE_BOX[1] * HS / NAT_H)
                ph, pw = self.eye_patch.shape[:2]
                base = out[by:by + ph, bx:bx + pw].astype(np.float32)
                a = (self.eye_mask * k)[:, :, None]
                merged = base * (1 - a) + self.eye_patch.astype(np.float32) * a
                out[by:by + ph, bx:bx + pw] = merged.astype(np.uint8)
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
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint)
        self.setWindowTitle('桌宠 P1 · 转台动效')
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
        if now >= self.next_idle:          # 待机：偶尔抖耳朵 / 晃一下
            r = random.random()
            if r < 0.55:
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
        img = to_qimage(arr)
        sc = self.out_scale
        feet = self.height() - 16
        cx = self.width() / 2.0
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)

        # 呼吸：2.6% 纵向起伏 + 极缓的横向缩放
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
            p.drawText(12, 20, 'P1 · %s · %.0f°' % (OUTFIT_NAME[self.stage.outfit], self.stage.yaw))
            p.setPen(QColor(40, 46, 58, 130))
            p.drawText(10, self.height() - 8, '左拖=转  右拖=挪  滚轮=缩放  双击=换装  空格=抖耳')
        p.end()


# ---------------------------------------------------------------- GIF
def render_pil(stage, scale=0.46):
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
    canvas.alpha_composite(im2, (int(W / 2 - im2.width / 2), int(H - 10 - im2.height)))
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

    # 1) 正面待机：呼吸 + 眨眼 + 抖耳
    st.blink_t = -1.0
    st.next_blink = 0.6
    for i in range(60):
        if i == 22:
            st.poke_ear(1.0)
        if i == 42:
            st.poke_sway(0.7)
        st.step(dt)
        push()

    # 2) 转一圈（看四个视角和压缩）
    for i in range(50):
        if 2 <= i < 44:
            st.drag(360.0 / 42.0 / 0.62, 0, dt)
        st.step(dt)
        push()

    # 3) 左右甩（弹簧和发丝/耳朵/裙摆的主角）
    for k in range(2):
        for i in range(9):
            st.drag(11.0 if k % 2 == 0 else -11.0, 0, dt)
            st.step(dt)
            push()
    for i in range(14):
        st.step(dt)
        push()

    # 4) 回到正面待机
    st.yaw_v = 0.0
    for i in range(30):
        target = 360.0
        d = (target - st.yaw) % 360.0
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
        p, n = export_gif(os.path.join(HERE, '_p1_demo.gif'))
        print(p, n, os.path.getsize(p))
    else:
        app = QApplication(sys.argv)
        w = Pet()
        w.show()
        sys.exit(app.exec_())






