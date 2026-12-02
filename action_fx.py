# -*- coding: utf-8 -*-
"""动作的 Live2D 式动效层。

这里没有"第几帧"的概念：呼吸、摆手、点头、翻页、飘音符、屏幕光……
全部是时间 t 的连续周期函数。好处有三个：

1. 任意时刻都能取到一帧，动作随时开始随时结束，不会缺帧；
2. 周期函数在小时间内连续，看不出接缝，所以可以一直循环；
3. 动作收起时乘一个淡出包络 env（0→1→0），人物会精确回到起始姿势，
   首帧和末帧是同一张图，不会闪回、也不会跳切。

特效画在屏幕坐标里，由调用方把精灵画布上的归一化坐标 project 过来；
每个特效也都夹在道具自己的范围内，所以不管哪套立绘都不会飘到脸上。
"""

import math

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import (QBrush, QColor, QFont, QLinearGradient, QPainter, QPolygonF,
                         QPainterPath, QPen)

TAU = math.pi * 2.0

ACCENT = '#8CB9EF'
WARM = '#FFF3DE'
PINK = '#F2A8C4'
MINT = '#A8DCCB'
INK3 = '#CFDAE8'

NOTE_COLORS = (ACCENT, WARM, PINK, MINT)

# 道具锚点（精灵画布归一化坐标）。所有动作立绘都是 640x960，贝斯是 860x1100，
# 下面的数值是按各自画布量的：书 / 杯 / 手柄 / 琴体各自的可见范围。
CUP = (0.318, 0.400, 0.540, 0.655)              # 左右上下
PAD = (0.345, 0.515, 0.556, 0.634)              # 手柄
BASS = (0.255, 0.505, 0.565, 0.840)             # 琴体
FLICK = (0.388, 0.653)                          # 拨弦那只手（指尖落在弦上）的位置



def _color(hex_str, alpha=255):
    c = QColor(hex_str)
    c.setAlpha(max(0, min(255, int(alpha))))
    return c


# --------------------------------------------------------------- 姿态驱动 ----
# (基础摆幅 px, 摆动频率 Hz, 倾斜幅度 deg, 倾斜频率, 上下浮动 px, 浮动频率)
POSE = {
    'sit':   (1.00, 0.150, 0.55, 0.110, 0.60, 0.28),
    'read':  (1.25, 0.180, 0.90, 0.130, 0.85, 0.30),
    'music': (2.05, 0.330, 2.20, 0.200, 1.30, 0.62),
    'game':  (0.85, 1.100, 0.50, 0.900, 0.65, 1.35),
    'drink': (0.85, 0.170, 1.05, 0.140, 0.65, 0.36),
    'play':  (1.80, 0.280, 1.55, 0.190, 1.05, 0.46),
    'beg':   (0.55, 0.420, 0.60, 0.350, 0.55, 0.55),
}

BEAT = {              # 每个动作自己的"节拍"长度（秒）
    'music': 0.80,
    'play': 0.55,
    'game': 0.34,
}


def _beat(t, period):
    """返回 (这一拍里的进度 k∈[0,1), 一拍内的包络 b∈[0,1])。"""
    if period <= 0:
        return 0.0, 0.0
    k = (t % period) / period
    return k, math.sin(math.pi * k)


def pose(action, t, env):
    """返回 (dx, dy, rot, sx, sy)；env=0 时与中性姿势完全一致。"""
    env = 0.0 if env < 0 else (1.0 if env > 1 else env)
    if env <= 0.0:
        return 0.0, 0.0, 0.0, 1.0, 1.0

    amp, f_sway, r_amp, f_rot, b_amp, f_bob = POSE.get(
        action, (0.0, 0.2, 0.0, 0.2, 0.0, 0.3))
    dx = amp * math.sin(TAU * f_sway * t)
    dy = b_amp * math.sin(TAU * f_bob * t + 0.6)
    rot = r_amp * math.sin(TAU * f_rot * t + 0.9)

    # 呼吸：横向略收、竖向略胀，幅度约 0.8%
    breath = 0.0080 * math.sin(TAU * 0.52 * t)
    if action == 'sit':
        breath = 0.0090 * math.sin(TAU * 0.42 * t)

    if action == 'music':
        k, b = _beat(t, BEAT['music'])
        dy -= 1.25 * b * b                       # 跟着 bass line 点头
        rot += 0.35 * math.sin(TAU * k) * b
    elif action == 'play':
        k, b = _beat(t, BEAT['play'])
        dy += 0.65 * b * b                       # 拨下去的沉肩
        rot += 0.30 * math.sin(TAU * k) * b
    elif action == 'game':
        k, b = _beat(t, BEAT['game'])
        dx += 0.75 * b * b                       # 连按的抽动
        dy -= 0.25 * b
    elif action == 'drink':
        # 一次"抬杯喝一口"：1.4 秒的窗口，首尾都是 0，接得上
        period, win = 4.6, 1.4
        if (t % period) < win:
            s = math.sin(math.pi * (t % period) / win)
            rot += 1.7 * s
            dy += 0.75 * s
    elif action == 'beg':
        # 讨饭：肩膀一抽一抽的，碗跟着抖，看得见"我在求你了"
        k, b = _beat(t, 1.55)
        dy += 0.90 * b
        rot += 0.55 * math.sin(TAU * k) * b
    elif action == 'read':
        # 翻页效果已经撤掉：看书就只剩呼吸 + 隔一会儿很轻地点一下头（像看完一行换行）
        period, win = 5.2, 1.1
        if (t % period) < win:
            s = math.sin(math.pi * (t % period) / win)
            dy += 0.22 * s
            rot += 0.12 * s

    dx *= env
    dy *= env
    rot *= env
    sx = (1.0 - breath * 0.55) * env + (1.0 - env)
    sy = (1.0 + breath) * env + (1.0 - env)
    return dx, dy, rot, sx, sy


# --------------------------------------------------------------- 小画具 ----
def _note(p, x, y, s, color, rot=0.0, alpha=255, beam=False):
    """画一个八分音符（符头 + 符干 + 符尾），用路径画，不依赖字体。
    先描一层很淡的白边，压在深色头发上也分得清。"""
    for halo, w in ((True, alpha), (False, alpha)):
        p.save()
        p.translate(x, y)
        p.rotate(rot)
        p.scale(s, s)
        if halo:
            pen = QPen(_color('#FFFFFF', alpha * 0.42), 3.0)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(0, 0), 2.0, 1.5)
        else:
            pen = QPen(_color(color, alpha), 1.5)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            p.setBrush(QBrush(_color(color, alpha)))
            p.drawEllipse(QPointF(0, 0), 2.4, 1.9)
            p.setPen(pen)
            p.drawLine(QPointF(2.2, -0.4), QPointF(2.2, -8.4))
            if beam:
                p.drawLine(QPointF(2.2, -8.4), QPointF(7.6, -7.2))
                p.drawLine(QPointF(7.6, -7.2), QPointF(7.6, 0.4))
                p.setPen(Qt.NoPen)
                p.drawEllipse(QPointF(5.4, 1.0), 2.2, 1.7)
            else:
                path = QPainterPath(QPointF(2.2, -8.4))
                path.quadTo(QPointF(6.6, -7.6), QPointF(5.8, -3.4))
                p.drawPath(path)
        p.restore()


def _spark(p, x, y, s, color, alpha):
    """四角星：两根带圆头的短线 + 中心亮点。"""
    if alpha <= 0:
        return
    pen = QPen(_color(color, alpha), 1.1)
    pen.setCapStyle(Qt.RoundCap)
    p.setPen(pen)
    p.drawLine(QPointF(x - s, y), QPointF(x + s, y))
    p.drawLine(QPointF(x, y - s), QPointF(x, y + s))
    p.setPen(Qt.NoPen)
    p.setBrush(_color(color, min(255, alpha + 40)))
    p.drawEllipse(QPointF(x, y), s * 0.5, s * 0.5)


def _ring(p, rect, radius, color, alpha, width=1.4):
    """一层柔光边（不用径向渐变，同心圆角框越外越淡）。"""
    for i, k in enumerate((2.4, 1.3, 0.4)):
        a = alpha * (0.22 if i == 0 else (0.45 if i == 1 else 1.0))
        p.setPen(QPen(_color(color, a), width))
        p.setBrush(Qt.NoBrush)
        r = rect.adjusted(-k, -k, k, k)
        p.drawRoundedRect(r, radius + k, radius + k)


def _rect(u0, v0, u1, v1, project):
    a = project(u0, v0)
    b = project(u1, v1)
    return QRectF(a, b).normalized()


# --------------------------------------------------------------- 动作特效 ----
def _fx_music(p, t, env, project):
    """彩色音符从耳机两侧飘出来，四个槽位交错出发，淡入淡出无缝循环。"""
    life, stagger = 2.2, 0.50
    origins = ((0.172, 0.235), (0.828, 0.245))
    for i in range(4):
        age = (t - i * stagger) % (life + stagger * 3)
        if age >= life:
            continue
        k = age / life
        fade = math.sin(math.pi * min(1.0, k * 1.1)) ** 0.65
        if fade <= 0.03:
            continue
        ou, ov = origins[i % 2]
        base = project(ou, ov)
        side = -1.0 if i % 2 == 0 else 1.0
        x = base.x() + side * (3.5 + 9.0 * k) + 1.8 * math.sin(TAU * (k * 1.4 + i * 0.25))
        y = base.y() - 34.0 * k - 1.5 * math.sin(TAU * k)
        s = 1.35 + 0.45 * k
        _note(p, x, y, s, NOTE_COLORS[i % len(NOTE_COLORS)],
              rot=side * (4.0 + 16.0 * k), alpha=int(240 * fade * env),
              beam=(i % 3 == 2))


def _fx_game(p, t, env, project):
    """手柄屏幕的光：连按时亮一下，配一点像素星光，像在打一局游戏。"""
    k, b = _beat(t, BEAT['game'])
    u0, u1, v0, v1 = PAD
    box = _rect(u0, v0, u1, v1, project)
    p.save()
    p.setClipRect(box.adjusted(-2.5, -2.5, 2.5, 2.5))
    _ring(p, box, 3.0, ACCENT, int((34 + 30 * b) * env))
    # 屏幕本身：压在手柄上的一层冷光，范围比手柄略小，像屏幕在发光
    screen = _rect(u0 + 0.030, v0 + 0.016, u1 - 0.024, v1 - 0.014, project)
    p.setPen(Qt.NoPen)
    g = QLinearGradient(screen.topLeft(), screen.bottomRight())
    g.setColorAt(0.0, _color('#CFE8FF', int((46 + 58 * b) * env)))
    g.setColorAt(1.0, _color('#86BCFF', int((30 + 44 * b) * env)))
    p.setBrush(QBrush(g))
    p.drawRoundedRect(screen, 2.0, 2.0)
    # 屏幕上一道扫光，随按键从左滑到右
    sx = screen.left() + (screen.width() - 2.0) * k
    p.setPen(QPen(_color('#FFFFFF', int(110 * b * env)), 1.0))
    p.drawLine(QPointF(sx, screen.top() + 0.8), QPointF(sx, screen.bottom() - 0.8))
    p.restore()
    for i in range(3):
        age = (t + i * 0.45) % 1.3
        kk = age / 1.3
        fd = math.sin(math.pi * kk)
        x = box.center().x() + (-5.0 + 4.0 * i)
        y = box.top() - 1.5 - 11.0 * kk
        _spark(p, x + 1.2 * math.sin(TAU * kk + i), y, 1.6,
               NOTE_COLORS[(i + 1) % 4], int(150 * fd * env))


def _fx_drink(p, t, env, project):
    """杯里往上冒的气泡 + 吸管口一缕冷气。"""
    u0, u1, v0, v1 = CUP
    p.save()
    for i in range(3):
        age = (t + i * 0.9) % 2.7
        k = age / 2.7
        fall = math.sin(math.pi * k)
        x = project(u0 + 0.016 + 0.026 * i, v0).x()
        y0 = project(u0, v1 - 0.012).y()
        y1 = project(u0, v0 + 0.030).y()
        y = y0 + (y1 - y0) * k
        x += 1.2 * math.sin(TAU * (k + i * 0.3))
        r = 1.5 + 0.7 * k
        p.setPen(QPen(_color('#FFFFFF', int(150 * fall * env)), 1.0))
        p.setBrush(QBrush(_color('#EAF5FF', int(120 * fall * env))))
        p.drawEllipse(QPointF(x, y), r, r * 0.92)
        p.setPen(Qt.NoPen)
        p.setBrush(_color('#FFFFFF', int(180 * fall * env)))
        p.drawEllipse(QPointF(x - r * 0.3, y - r * 0.3), 0.6, 0.6)
    # 冷气：两条很淡的曲线，慢慢左右摆
    pen = QPen(_color('#DCEBFF', int(54 * env)), 1.0)
    p.setPen(pen)
    for i in range(2):
        bx = project(u0 + 0.030 + 0.018 * i, v0).x()
        by = project(u0, v0 - 0.004).y()
        path = QPainterPath(QPointF(bx, by))
        path.cubicTo(QPointF(bx + 2.6, by - 4.0), QPointF(bx - 2.2, by - 7.0),
                     QPointF(bx + 1.2 + 1.6 * math.sin(TAU * t * 0.26 + i),
                             by - 10.5))
        p.drawPath(path)
    p.restore()


def _fx_play(p, t, env, project):
    """拨弦：手指压下去的那一下亮起来，弦上有两道振动纹，两拍飘一个音符。

    女仆装原来只有一张贝斯帧（没有"手压弦"的第二姿势），所以拨弦完全靠这一层
    撑起来：火花的中心放在拨弦手上，不是琴身中心；再补一道顺着手指方向拖出来的
    拨动残影，看起来是"手指拨过去"而不是"琴上闪了一下"。
    """
    k, b = _beat(t, BEAT['play'])
    u0, u1, v0, v1 = BASS
    fu, fv = FLICK
    fx = project(fu, fv).x()
    fy = project(fu, fv).y()

    # 1) 指尖压弦那一下：一小团暖光（手指落下去的位置，不是琴身中心）
    pr = 1.6 + 1.6 * b
    p.setPen(Qt.NoPen)
    p.setBrush(_color(WARM, int(150 * b * b * env)))
    p.drawEllipse(QPointF(fx, fy), pr, pr * 0.85)

    # 2) 拨到弦上的那一点：亮一颗星，再往弦的方向拉三四道很短的飞线
    _spark(p, fx, fy, 2.6, WARM, int(255 * b * b * env))
    fl = int(140 * b * b * env)
    if fl > 10:
        pen = QPen(_color(WARM, fl), 0.8)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        for ang, ln in ((-16, 4.4), (26, 5.2), (64, 3.6)):
            r = math.radians(ang)
            p.drawLine(QPointF(fx + math.cos(r) * 2.0, fy + math.sin(r) * 2.0),
                       QPointF(fx + math.cos(r) * ln, fy + math.sin(r) * ln))

    # 3) 弦的振动纹：贴着琴身，两道同心的短弧，随拍衰减
    p.save()
    p.setClipRect(_rect(u0, v0 - 0.04, u1, v1, project).adjusted(-2, -2, 2, 2))
    for i in range(2):
        a = int(138 * b * env * (1.0 - 0.42 * i))
        if a <= 0:
            continue
        pen = QPen(_color(WARM if i == 0 else ACCENT, a), 1.0)
        p.setPen(pen)
        r = 4.4 + 2.8 * i
        p.drawArc(QRectF(fx - r + 1.2, fy + 1.0 - r * 0.55, r * 2, r * 1.10),
                  int(8 * 16), int(150 * 16))
    p.restore()

    # 4) 音符从琴颈末端上方飘出去，两拍一个
    period = BEAT['play'] * 2
    kk = (t % period) / period
    fd = math.sin(math.pi * min(1.0, kk * 1.25))
    if fd > 0.03:
        ox = project(0.775, 0.0).x()
        oy = project(0.0, 0.400).y()
        _note(p, ox + 3.0 * kk, oy - 22.0 * kk, 1.3, ACCENT,
              rot=10.0 * kk, alpha=int(215 * fd * env))


def _fx_walk(p, t, env, project, step_phase=0.0):
    """落脚的一刻，鞋底扬起一小团灰。"""
    fade = max(0.0, 1.0 - step_phase)
    if fade <= 0.02:
        return
    for i, u in enumerate((0.36, 0.58)):
        if step_phase > 0.55 and i == 1:
            continue
        base = project(u, 0.945)
        r = 1.8 + 3.6 * (1.0 - fade)
        p.setPen(Qt.NoPen)
        p.setBrush(_color('#D8E3F2', int(52 * fade * env)))
        p.drawEllipse(QPointF(base.x(), base.y()), r, r * 0.45)


# ------------------------------------------------------------- 贴屏探头星光 ----
# 悬停爆发的位置（相对探头立绘矩形归一化）。都落在头/发梢那一侧，不压脸。
_PEEK_BURST = ((0.88, 0.06), (0.62, 0.02), (0.99, 0.22), (0.46, 0.12), (0.78, 0.31), (0.90, 0.45))
_PEEK_TWINKLE = (0.94, 0.34)
STAR_GOLD = '#F7C948'


def _peek_pt(rect, edge, u, v):
    """归一化坐标 → 窗口坐标；贴右边时左右镜像，星星永远撒在屏幕内侧。"""
    uu = u if edge == 'left' else (1.0 - u)
    return rect.left() + rect.width() * uu, rect.top() + rect.height() * v


def _sparkle(p, x, y, r, rot, color, alpha, core=True):
    """四角星光（凹边的菱形），比 _spark 那两根线更亮更显眼，小尺寸也认得出。"""
    if alpha <= 2 or r <= 0.4:
        return
    k = 0.24
    pts = ((0.0, -r), (r * k, -r * k), (r, 0.0), (r * k, r * k),
           (0.0, r), (-r * k, r * k), (-r, 0.0), (-r * k, -r * k))
    p.save()
    p.translate(x, y)
    p.rotate(rot)
    path = QPainterPath(QPointF(pts[0][0], pts[0][1]))
    for px, py in pts[1:]:
        path.lineTo(QPointF(px, py))
    path.closeSubpath()
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(_color(color, int(alpha * 0.16))))
    p.drawEllipse(QPointF(0, 0), r * 1.45, r * 1.45)    # 一层柔光，星星才"亮"
    p.setBrush(QBrush(_color(color, alpha)))
    p.drawPath(path)
    if core:
        p.setBrush(QBrush(_color('#FFFFFF', int(alpha * 0.85))))
        p.drawEllipse(QPointF(0, 0), r * 0.20, r * 0.20)
    p.restore()


def peek_spark(p, t, env, rect, edge):
    """鼠标落到贴边探头的身上时的特效。

    t   从鼠标接触开始算的秒数——前 0.7 秒放一串四角星光，之后留一颗慢慢眨；
    env 悬停包络，鼠标移开时整个特效跟着收回去，不会闪一下消失；
    rect 立绘当时的矩形（窗口坐标），edge 'left'/'right'。
    另外在贴屏那条边上加一层很淡的暖光，像屏幕缝里漏出来的光打在头发上。
    """
    if env <= 0.02 or rect is None or rect.width() < 2.0:
        return
    p.save()
    p.setRenderHint(QPainter.Antialiasing, True)

    # 1) 屏沿漏光：最边上一条极细的亮线 + 往里一层很淡的暖光，
    #    像屏幕缝里漏出来的光打在头发上；不做成整块色带，不然像贴了一条墙纸
    wall_x = rect.right() if edge == 'right' else rect.left()
    inward = 1.0 if edge == 'left' else -1.0
    top = rect.top() - 2.0
    hgt = rect.height() * 0.72
    p.setPen(Qt.NoPen)
    span = 16.0 * max(0.35, env)
    g = QLinearGradient(wall_x, 0.0, wall_x + inward * span, 0.0)
    g.setColorAt(0.0, _color('#FFF3DA', int(52 * env)))
    g.setColorAt(0.45, _color('#FFE7BE', int(20 * env)))
    g.setColorAt(1.0, _color(WARM, 0))
    p.setBrush(QBrush(g))
    lo = min(wall_x, wall_x + inward * span)
    p.drawRect(QRectF(lo, top, span, hgt))
    # 贴屏那一列的亮线：只有 2.5px，越到两头越短，看起来是"光"不是"边"
    lw = 2.5
    p.setBrush(QBrush(_color('#FFF6E2', int(150 * env))))
    lx = wall_x - lw * 0.5 if edge == 'left' else wall_x - lw * 0.5
    p.drawRect(QRectF(lx, top + 2.0, lw, hgt - 4.0))

    # 2) 接触那一下：六颗星错开爆出去，越飞越大、越淡，往外侧飘
    for i, (u, v) in enumerate(_PEEK_BURST):
        age = t - i * 0.10
        if age < 0.0 or age > 0.70:
            continue
        k = age / 0.70
        fade = math.sin(math.pi * min(1.0, k * 1.06)) ** 0.65
        if fade <= 0.05:
            continue
        r = 2.2 + 3.4 * (1.0 - (1.0 - k) ** 2)
        x, y = _peek_pt(rect, edge, u, v)
        x += inward * (1.5 + 7.5 * k)
        y -= 5.2 * k + 1.2 * math.sin(TAU * k + i)
        _sparkle(p, x, y, r, 12.0 * k * (1.0 if i % 2 else -1.0),
                 STAR_GOLD, int(250 * fade * env))

    # 3) 一直挂着的那颗：慢呼吸，说明"我在看你"
    tw = 0.5 + 0.5 * math.sin(TAU * t / 1.7)
    x, y = _peek_pt(rect, edge, _PEEK_TWINKLE[0], _PEEK_TWINKLE[1])
    _sparkle(p, x, y, 1.3 + 1.5 * tw, 6.0 * tw, '#FFE3A6',
             int(200 * (0.35 + 0.65 * tw) * env))
    p.restore()


# ------------------------------------------------------- 贴底（任务栏 / 窗口沿）星光 ----
# 和左右探头同一套规矩：人不动的时候只有一点点接触暖光，鼠标摸上来才爆星。
# 位置都躲开脸，落在头发两侧和拳边，爆出去以后小幅上飘。
_BOT_BURST = ((0.16, 0.30), (0.84, 0.26), (0.06, 0.52), (0.94, 0.46),
              (0.30, 0.06), (0.72, 0.04))
_BOT_TWINKLE = (0.95, 0.38)      # 挂着的那颗，跟左右探头一样在发梢那一侧


def bottom_spark(p, t, env, rect):
    """贴底吸附（任务栏 / 窗口上沿下沿）的星光。

    t   从鼠标接触开始算的秒数：前 0.7 秒错开爆六颗，之后留一颗慢慢眨；
    env 悬停包络，鼠标移开就整体收回；
    rect 立绘"真的有像素"的那块矩形（窗口坐标）——不是画布矩形，星星才贴着人。
    另外拳下沿一直有一层极淡的暖光，像任务栏的光反到手上（这个不算星，留着）。
    """
    if rect is None or rect.width() < 2.0:
        return
    p.save()
    p.setRenderHint(QPainter.Antialiasing, True)

    # 0) 接触线暖光：一条极窄的渐变，跟人动不动无关
    base = rect.bottom()
    hgt = 11.0
    g = QLinearGradient(0.0, base - hgt, 0.0, base)
    breathe = 0.82 + 0.18 * math.sin(TAU * t / 4.6)
    g.setColorAt(0.0, _color(WARM, 0))
    g.setColorAt(0.62, _color('#FFE9C4', int(10 * breathe)))
    g.setColorAt(1.0, _color('#FFF4DC', int(30 * breathe)))
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(g))
    p.drawRect(QRectF(rect.left() + rect.width() * 0.16, base - hgt,
                      rect.width() * 0.68, hgt))

    if env <= 0.02:
        p.restore()
        return

    # 1) 摸上来那一下：六颗星错开往外上方爆，越飞越大、越淡
    for i, (u, v) in enumerate(_BOT_BURST):
        age = t - i * 0.10
        if age < 0.0 or age > 0.70:
            continue
        k = age / 0.70
        fade = math.sin(math.pi * min(1.0, k * 1.06)) ** 0.65
        if fade <= 0.05:
            continue
        r = 2.2 + 3.4 * (1.0 - (1.0 - k) ** 2)
        x = rect.left() + rect.width() * u + (3.0 if u > 0.5 else -3.0) * k
        y = rect.top() + rect.height() * v - (7.0 * k + 1.2 * math.sin(TAU * k + i))
        _sparkle(p, x, y, r, 13.0 * k * (1.0 if i % 2 else -1.0),
                 STAR_GOLD, int(250 * fade * env))

    # 2) 一直挂着的那颗：慢呼吸，跟左右探头同一节奏
    tw = 0.5 + 0.5 * math.sin(TAU * t / 1.7)
    x = rect.left() + rect.width() * _BOT_TWINKLE[0]
    y = rect.top() + rect.height() * _BOT_TWINKLE[1]
    _sparkle(p, x, y, 1.3 + 1.5 * tw, 6.0 * tw, '#FFE3A6',
             int(200 * (0.35 + 0.65 * tw) * env))
    p.restore()


def draw(p, action, t, env, project, step_phase=0.0, book='stand', sheet=None):
    """在已经画好人物的画布上叠特效；env 同时收住所有透明度。
    book 传当前服装名（每套立绘的书/琴摆的位置不一样）；sheet 是立绘本身
    （在精灵像素空间里，用来把"真的一页纸"搬起来翻），没有就退化成程序化纸色。"""
    if env <= 0.001 or action is None:
        return
    p.save()
    p.setRenderHint(QPainter.Antialiasing, True)
    if action == 'music':
        _fx_music(p, t, env, project)
    elif action == 'game':
        _fx_game(p, t, env, project)
    elif action == 'drink':
        _fx_drink(p, t, env, project)
    elif action == 'play':
        _fx_play(p, t, env, project)
    elif action == 'walk':
        _fx_walk(p, t, env, project, step_phase)
    p.restore()
