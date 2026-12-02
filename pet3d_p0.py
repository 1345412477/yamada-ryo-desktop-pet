"""桌宠 3D 化 P0 原型：转台 + 弹簧。

不是真 3D 网格，是用三方向立绘（正 / 侧 / 背）做的"纸片转台"：
每个视角按偏离角度做横向压缩，到 ±45° 处换下一个视角 —— 压缩量在接缝两边
是连续的，所以换图时不会跳，也不会出现两张脸叠在一起的重影。

先验证三件事：透明悬浮窗、自由旋转的手感、拖拽产生的弹簧摇晃（含发丝/耳朵）。

    python pet3d_p0.py            # 开窗玩
    python pet3d_p0.py --gif      # 只导出演示 GIF
"""
import os
import sys
import math
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from PyQt5.QtCore import Qt, QTimer, QPoint
from PyQt5.QtGui import QImage, QPainter, QColor, QFont, QPixmap
from PyQt5.QtWidgets import QApplication, QWidget

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, 'pet_assets')

NAT_W, NAT_H = 640, 960          # 立绘原始画布
WS, HS = 480, 720                # 内部工作分辨率

OUTFITS = [('school', 'stand'), ('maid', 'maid_stand'), ('stage', 'stage_stand')]
OUTFIT_NAME = {'school': '校服', 'maid': '女仆装', 'stage': '演出服'}

HAIR_MAX = 17.0                  # 发丝横向最大位移（工作分辨率像素）
SQUEEZE_MIN = 0.60               # 最侧的时候横向压到多窄（3 个真实角度只能压到 ±45°）
NECK_MIN, NECK_MAX = 0.34, 0.54  # 脖子大概在这一段里找


# ---------------------------------------------------------------- 素材
def load_view(prefix, kind):
    p = os.path.join(ASSETS, '%s_%s.png' % (prefix, kind))
    im = Image.open(p).convert('RGBA').resize((WS, HS), Image.LANCZOS)
    arr = np.asarray(im, dtype=np.uint8)
    # 统一成 BGRA：后面 QImage 用 Format_ARGB32（小端序就是 B,G,R,A）
    return np.ascontiguousarray(arr[:, :, [2, 1, 0, 3]])


def find_neck(a):
    """立绘里最窄的那一行（脖子）：取这段高度里不透明像素最少的一行。"""
    mass = (a[:, :, 3] > 128).sum(axis=1)
    lo, hi = int(HS * NECK_MIN), int(HS * NECK_MAX)
    seg = mass[lo:hi]
    if not len(seg):
        return int(HS * 0.45)
    return lo + int(np.argmin(seg))


class Model:
    """一套服装的四个转台角度：正 / 侧 / 背 / 另一侧（侧图镜像）。"""

    def __init__(self, prefix):
        front = load_view(prefix, 'normal')
        side = load_view(prefix, 'side')
        back = load_view(prefix, 'back')
        self.views = [front, side, back, side[:, ::-1]]
        self.neck = find_neck(front)
        rows = np.where((front[:, :, 3] > 128).any(axis=1))[0]
        self.top = int(rows[0]) if len(rows) else 0
        self.bottom = int(rows[-1]) if len(rows) else HS - 1
        # 每行离头顶越近，发丝甩得越多；到脖子处归零 → 接缝处位移为 0，不会撕开
        span = max(1.0, float(self.neck - self.top))
        self.sway_w = np.zeros(HS, dtype=np.float32)
        for y in range(self.top, self.neck):
            self.sway_w[y] = ((self.neck - y) / span) ** 1.5


# ---------------------------------------------------------------- 转台
class Stage:
    def __init__(self):
        self.models = {}
        self.outfit = 'maid'
        self.yaw = 0.0
        self.yaw_v = 0.0
        self.sway = 0.0          # 整体倾斜（度），绕脚底
        self.sway_v = 0.0
        self.hair = 0.0          # 发丝横向位移（像素）
        self.hair_v = 0.0
        self.bob_t = 0.0
        self._cache = {}

    def model(self):
        m = self.models.get(self.outfit)
        if m is None:
            m = Model(dict(OUTFITS)[self.outfit])
            self.models[self.outfit] = m
        return m

    # -- 输入 --
    def drag(self, dx, dy, dt):
        """左键横拖：转；速度顺手喂给弹簧。"""
        turn = dx * 0.62
        self.yaw = (self.yaw + turn) % 360.0
        if dt > 0:
            self.yaw_v = 0.65 * self.yaw_v + 0.35 * (turn / dt)
        self.sway_v += -dx * 0.55
        self.hair_v += -dx * 1.10

    # -- 每帧 --
    def step(self, dt):
        dt = min(dt, 0.05)
        self.bob_t += dt
        if abs(self.yaw_v) > 0.01:
            self.yaw = (self.yaw + self.yaw_v * dt) % 360.0
            self.yaw_v *= 0.90 ** (dt * 60.0)
        else:
            self.yaw_v = 0.0
        self.sway_v += (-self.sway * 46.0 - self.sway_v * 8.4) * dt
        self.sway += self.sway_v * dt
        target = -self.sway * 1.9 + self.yaw_v * 2.6
        target = max(-HAIR_MAX, min(HAIR_MAX, target))
        self.hair_v += ((target - self.hair) * 120.0 - self.hair_v * 13.0) * dt
        self.hair += self.hair_v * dt
        self.hair = max(-HAIR_MAX, min(HAIR_MAX, self.hair))

    # -- 取图：视角 + 横向压缩 + 发丝弯曲 --
    def pick(self):
        """返回 (视角索引, 偏离角度 -45..45)，用来决定画哪张、压多窄。"""
        a = self.yaw % 360.0
        idx = int((a + 45.0) // 90.0) % 4
        off = a - idx * 90.0
        if off > 180.0:
            off -= 360.0
        if off < -180.0:
            off += 360.0
        return idx, off

    def squash(self):
        idx, off = self.pick()
        return idx, off, max(SQUEEZE_MIN, math.cos(math.radians(abs(off))) ** 0.90)

    def frame(self):
        """合成当前视角 + 发丝横向弯曲，返回 (BGRA uint8, 视角索引)。"""
        m = self.model()
        idx, off, _sx = self.squash()
        key = (self.outfit, idx)
        arr = self._cache.get(key)
        if arr is None:
            arr = m.views[idx].copy()
            self._cache[key] = arr
            if len(self._cache) > 12:
                self._cache = {key: arr}
        out = arr.copy()

        shift = np.rint(self.hair * m.sway_w).astype(np.int32)
        rows = np.nonzero(shift)[0]
        if len(rows) and abs(self.hair) > 0.4:
            for s in np.unique(shift[rows]):
                sel = rows[shift[rows] == s]
                block = out[sel]
                if s > 0:
                    block[:, s:, :] = block[:, :-s, :].copy()
                    block[:, :s, :] = 0
                else:
                    block[:, :s, :] = block[:, -s:, :].copy()
                    block[:, s:, :] = 0
                out[sel] = block
        return out, idx

    def shadow_png(self):
        w = int(WS * 0.60)
        h = max(12, int(HS * 0.085))
        im = Image.new('L', (w, h), 0)
        d = ImageDraw.Draw(im)
        d.ellipse((w * 0.06, h * 0.18, w * 0.94, h * 0.82), fill=150)
        im = im.filter(ImageFilter.GaussianBlur(h * 0.18))
        a = np.asarray(im, dtype=np.uint8)
        rgba = np.zeros((h, w, 4), dtype=np.uint8)
        rgba[:, :, 0] = 26
        rgba[:, :, 1] = 28
        rgba[:, :, 2] = 38
        rgba[:, :, 3] = a
        return rgba


def to_qimage(arr):
    """BGRA uint8 → QImage（拷一份，别让 Qt 抓住临时 numpy 内存）。"""
    h, w = arr.shape[:2]
    return QImage(arr.data, w, h, w * 4, QImage.Format_ARGB32).copy()


# ---------------------------------------------------------------- 窗口
class P0Window(QWidget):
    def __init__(self):
        super().__init__()
        self.stage = Stage()
        self.out_i = OUTFITS.index(('maid', 'maid_stand'))
        self.out_scale = 0.88
        self.drag_left = False
        self.drag_right = False
        self.last = QPoint()
        self.show_hud = True
        self.setWindowTitle('桌宠 3D 原型 P0')
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.resize(*self.win_size())
        s = QApplication.primaryScreen().availableGeometry()
        self.move(s.right() - self.width() - 120, s.bottom() - self.height() - 30)
        self._shadow = QPixmap.fromImage(to_qimage(self.stage.shadow_png()))
        self._img = None
        self.last_t = time.perf_counter()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(16)

    def win_size(self):
        return (int(WS * self.out_scale) + 40, int(HS * self.out_scale) + 34)

    def _tick(self):
        now = time.perf_counter()
        dt = now - self.last_t
        self.last_t = now
        self.stage.step(dt)
        self.update()

    # -- 交互：左拖=旋转，右拖=搬窗口，滚轮=缩放，双击=换装 --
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
        elif self.drag_right:
            self.move(self.pos() + d)

    def mouseReleaseEvent(self, e):
        self.drag_left = False
        self.drag_right = False

    def mouseDoubleClickEvent(self, e):
        self.out_i = (self.out_i + 1) % len(OUTFITS)
        self.stage.outfit = OUTFITS[self.out_i][0]

    def wheelEvent(self, e):
        step = 0.06 if e.angleDelta().y() > 0 else -0.06
        self.out_scale = max(0.5, min(1.0, self.out_scale + step))
        self.resize(*self.win_size())
        self.update()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.close()
        elif e.key() == Qt.Key_H:
            self.show_hud = not self.show_hud
            self.update()

    # -- 画 --
    def paintEvent(self, ev):
        arr, idx = self.stage.frame()
        img = to_qimage(arr)
        idx2, off, sx = self.stage.squash()
        sc = self.out_scale
        feet = self.height() - 18
        cx = self.width() / 2.0

        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)

        # 接触影：倾斜时往反方向挪一点、略变宽
        sh_w = int(self._shadow.width() * sc * (1.0 + abs(self.stage.sway) * 0.004))
        sh_h = int(self._shadow.height() * sc * 1.35)
        p.setOpacity(0.40)
        p.drawPixmap(int(cx - sh_w / 2 + self.stage.sway * 0.5),
                     int(feet - sh_h * 0.42), sh_w, sh_h, self._shadow)
        p.setOpacity(1.0)

        bob = math.sin(self.stage.bob_t * 2.0 * math.pi / 3.6) * 2.0
        p.save()
        p.translate(cx, feet + bob)
        p.rotate(-self.stage.sway * 0.55)
        p.scale(sc * sx, sc)                      # 横向压缩 = 假透视
        p.drawImage(QPoint(-WS // 2, -HS), img)
        p.restore()

        if self.show_hud:
            p.setFont(QFont('Microsoft YaHei', 8))
            p.setPen(QColor(40, 46, 58, 175))
            p.drawText(12, 20, 'P0 转台 · %s · %.0f°' % (
                OUTFIT_NAME[self.stage.outfit], self.stage.yaw))
            p.setPen(QColor(40, 46, 58, 130))
            p.drawText(10, self.height() - 8,
                       '左拖=旋转  右拖=挪窗口  滚轮=缩放  双击=换装  H=藏字')
        p.end()


# ---------------------------------------------------------------- GIF
def render_pil(stage, scale=0.55, size=None):
    arr, _ = stage.frame()
    idx, off, sx = stage.squash()
    rgba = np.ascontiguousarray(arr[:, :, [2, 1, 0, 3]])
    im = Image.fromarray(rgba, 'RGBA')
    if abs(sx - 1.0) > 0.002:
        w = max(2, int(im.width * sx))
        im = im.resize((w, im.height), Image.BILINEAR)

    sh = Image.fromarray(stage.shadow_png(), 'RGBA')
    sh = sh.resize((int(sh.width * (1.0 + abs(stage.sway) * 0.004)), sh.height), Image.BILINEAR)

    W = int(WS * scale) + 24
    H = int(HS * scale) + 26
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    feet = H - 14
    bob = math.sin(stage.bob_t * 2.0 * math.pi / 3.6) * 1.4

    s2 = sh.resize((max(2, int(sh.width * scale)), max(2, int(sh.height * scale))), Image.BILINEAR)
    canvas.alpha_composite(s2, (int(W / 2 - s2.width / 2 + stage.sway * scale * 0.5),
                                int(feet - s2.height * 0.42)))

    im2 = im.resize((max(2, int(im.width * scale)), max(2, int(im.height * scale))), Image.LANCZOS)
    rot = -stage.sway * 0.55
    if abs(rot) > 0.15:
        im2 = im2.rotate(rot, resample=Image.BICUBIC, expand=True)
    canvas.alpha_composite(im2, (int(W / 2 - im2.width / 2), int(feet + bob - im2.height)))
    return canvas


def export_gif(path, outfit='maid', fps=25, scale=0.46):
    st = Stage()
    st.outfit = outfit
    frames = []
    dt = 1.0 / fps

    def push():
        im = render_pil(st, scale=scale)
        bg = Image.new('RGBA', im.size, (238, 243, 249, 255))
        bg.alpha_composite(im)
        frames.append(bg.convert('RGB'))

    # 第 1 段：慢慢转一圈，看四个视角和压缩
    for i in range(52):
        if 3 <= i < 45:
            st.drag(360.0 / 42.0 / 0.62, 0, dt)
        st.step(dt)
        push()
    # 第 2 段：停住，用惯性余速再转一点
    st.yaw_v = 200.0
    for i in range(12):
        st.step(dt)
        push()
    # 第 3 段：左右来回甩，看弹簧和发丝（这段是"摇晃感"的主角）
    for k in range(3):
        for i in range(8):
            st.drag(10.0 if k % 2 == 0 else -10.0, 0, dt)
            st.step(dt)
            push()
        for i in range(6):
            st.step(dt)
            push()
    # 第 4 段：松手回正
    st.yaw_v = 0.0
    for i in range(14):
        st.step(dt)
        push()

    pal = [f.quantize(colors=96, method=Image.MEDIANCUT) for f in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:],
                duration=int(1000 / fps), loop=0, optimize=True, disposal=2)
    return path, len(frames)


def main():
    app = QApplication(sys.argv)
    if '--gif' in sys.argv:
        p, n = export_gif(os.path.join(HERE, '_p0_rotunda.gif'))
        print('saved', p, n, 'frames')
        return
    w = P0Window()
    w.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
