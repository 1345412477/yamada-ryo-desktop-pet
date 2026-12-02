# -*- coding: utf-8 -*-
"""ui_kit —— 桌宠的界面层。

所有浮层都由 QPainter 自己画：雾白玻璃卡片、大圆角、柔和的蓝色投影、
一根细到几乎看不见的描边，强调色只有一种安静的蓝。程序里不再出现
系统原生菜单、原生标题栏、原生下拉框、复选框和单选框。
"""
import numpy as np
import os
import sys

from PyQt5.QtCore import (Qt, QEvent, QEventLoop, QPoint, QPointF, QRect, QRectF,
                          QSize, QPropertyAnimation, QEasingCurve, QTimer,
                          pyqtSignal, pyqtProperty)
from PyQt5.QtGui import (QBrush, QColor, QFont, QFontDatabase, QFontMetrics,
                         QImage, QLinearGradient, QPainter, QPainterPath, QPen,
                         QPixmap, QPalette, QCursor)
from PyQt5.QtWidgets import (QApplication, QHBoxLayout, QLabel, QLineEdit,
                             QPlainTextEdit, QVBoxLayout, QWidget)

# ---------------------------------------------------------------- tokens ----
# 全套只有三种材质色：雾蓝（亮部）· 灰（主体）· 暖白（反光），叠在一起就是液态玻璃。
INK = '#FCF5E8'      # 暖白 · 主文字
INK2 = '#E4E9F1'     # 浅灰白 · 次要文字
INK3 = '#CFDAE8'     # 雾蓝灰 · 辅助文字
HAIR = '#A9BDD6'     # 发丝边
ACCENT = '#8CB9EF'   # 亮雾蓝
ACCENT_D = '#BFDAFA'
GLASS_TOP = '#5E7796'    # 雾蓝 · 玻璃受光的一角
GLASS_MID = '#455B79'    # 灰蓝 · 玻璃主体
GLASS_BOT = '#26334A'    # 深灰蓝 · 背光的一角
GLASS_EDGE = '#8AB0DC'   # 冷雾蓝 · 折射边
WARM = '#FFF3DE'         # 暖白 · 高光与反光


def rgba(hexs, a):
    c = QColor(hexs)
    c.setAlpha(max(0, min(255, int(a))))
    return c


_FAMILY = None


def family():
    """第一顺位是可用的系统 UI 字体；中英文混排下都不会掉回衬线体。"""
    global _FAMILY
    if _FAMILY is None:
        try:
            fams = set(QFontDatabase().families())
        except Exception:
            fams = set()
        for f in ('PingFang SC', 'Microsoft YaHei UI', 'Microsoft YaHei',
                  'Noto Sans CJK SC', 'Source Han Sans SC', 'Segoe UI'):
            if f in fams:
                _FAMILY = f
                break
        else:
            _FAMILY = QApplication.font().family()
    return _FAMILY


def font(px, weight=QFont.Normal, tracking=0.0):
    f = QFont(family())
    f.setPixelSize(px)
    f.setWeight(weight)
    f.setStyleStrategy(QFont.PreferAntialias)
    if tracking:
        f.setLetterSpacing(QFont.AbsoluteSpacing, tracking)
    return f


def text_width(f, s):
    fm = QFontMetrics(f)
    try:
        return fm.horizontalAdvance(s)
    except Exception:
        return fm.width(s)


# ---------------------------------------------------------------- shadow ----
_SHADOW_CACHE = {}
_NOISE = None


def _noise_tile():
    """极淡的冷色颗粒，让大面积玻璃不出现色带、更像真实磨砂。"""
    global _NOISE
    if _NOISE is None:
        n = 96
        rnd = np.random.RandomState(3)
        a = rnd.randint(0, 12, (n, n)).astype(np.uint8)
        buf = np.zeros((n, n, 4), np.uint8)
        buf[..., 0] = 226
        buf[..., 1] = 240
        buf[..., 2] = 252
        buf[..., 3] = a
        _NOISE = QPixmap.fromImage(
            QImage(buf.tobytes(), n, n, n * 4, QImage.Format_ARGB32).copy())
    return _NOISE


def _box_blur(a, r):
    if r <= 0:
        return a
    pad = np.pad(a, ((0, 0), (r, r + 1)), mode='constant')
    cs = np.cumsum(pad, axis=1)
    a = (cs[:, 2 * r + 1:] - cs[:, :-(2 * r + 1)]) / (2 * r + 1)
    pad = np.pad(a, ((r, r + 1), (0, 0)), mode='constant')
    cs = np.cumsum(pad, axis=0)
    a = (cs[2 * r + 1:, :] - cs[:-(2 * r + 1), :]) / (2 * r + 1)
    return a


def shadow_image(w, h, radius, spread=20, dy=9, peak=84):
    """一次算好、按尺寸缓存：比逐层描边更接近真实的高斯投影。"""
    w, h = max(1, int(w)), max(1, int(h))
    key = (w, h, int(radius), spread, dy, peak)
    cached = _SHADOW_CACHE.get(key)
    if cached is not None:
        return cached
    W, H = w + spread * 2, h + spread * 2
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    x0, y0 = float(spread), float(spread + dy)
    x1, y1 = x0 + w, y0 + h
    dx = np.maximum(np.maximum(x0 + radius - xx, xx - (x1 - radius)), 0.0)
    dyy = np.maximum(np.maximum(y0 + radius - yy, yy - (y1 - radius)), 0.0)
    mask = (np.sqrt(dx * dx + dyy * dyy) <= radius).astype(np.float32)
    mask = _box_blur(mask, max(1, int(spread * 0.55)))
    mask = _box_blur(mask, max(1, int(spread * 0.34)))
    alpha = np.clip(mask * peak, 0, 255).astype(np.uint8)
    buf = np.zeros((H, W, 4), np.uint8)
    buf[..., 0] = 74          # B
    buf[..., 1] = 52          # G
    buf[..., 2] = 32          # R
    buf[..., 3] = alpha
    img = QImage(buf.tobytes(), W, H, W * 4, QImage.Format_ARGB32).copy()
    if len(_SHADOW_CACHE) > 32:
        _SHADOW_CACHE.clear()
    _SHADOW_CACHE[key] = img
    return img


def draw_shadow(p, rect, radius, spread=20, dy=9, peak=84):
    w, h = int(round(rect.width())), int(round(rect.height()))
    img = shadow_image(w, h, radius, spread, dy, peak)
    p.drawImage(QPointF(rect.left() - spread, rect.top() - spread), img)


def draw_liquid_shadow(p, rect, radius, heavy=False, lift=1.0):
    """三层阴影：远处的环境影 + 中景的扩散影 + 贴边的接触影。

    只叠两层时卡片像贴纸，加一层中景才有真正的厚度：
    越靠近地面越紧、越暗，往上看则慢慢散成一片雾。
    """
    draw_shadow(p, rect, radius, spread=int(48 * lift) if heavy else int(36 * lift),
                dy=int(32 * lift) if heavy else int(22 * lift),
                peak=int(78 * lift) if heavy else 60)
    draw_shadow(p, rect, radius, spread=int(22 * lift), dy=int(13 * lift),
                peak=int(88 * lift))
    draw_shadow(p, rect, radius, spread=9, dy=3, peak=150)


# ----------------------------------------------------------------- glass ----
# 卡片底图：玻璃背后的一层山田凉。图是预处理过的（模糊、压饱和、裁 4:3），
# 这里只做 cover 裁切和缓存，绝不每帧现算模糊。
CARD_PHOTO_ALPHA = 0.66

# 四款主背景的展示名；通知条有自己的宽幅图，不参与这套选择
CARD_BG_NAMES = {
    'wall': '城市傍晚',
    'rain': '阴雨绵绵',
    'night': '星辉灿烂',
    'bass': '舞台时刻',
    'toast': '夜色',
}
CARD_BG_ORDER = ['wall', 'rain', 'night', 'bass']

_CARD_BG = {}
_CARD_COVER = {}
_CARD_BG_PICK = None        # 设置里选中的那一款；None 表示各卡片按默认分配
_CARD_BG_CUSTOM = None      # 用户上传的图片路径
_CARD_BG_CUSTOM_PM = None


def _asset(name):
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, 'pet_assets', name)


def card_photo(name):
    """按名字取一张卡片底图；第一次顺手把内置的都读进来。"""
    if name == '__custom__':
        return _CARD_BG_CUSTOM_PM
    if not _CARD_BG:
        for n in ('wall', 'rain', 'night', 'bass', 'toast'):
            p = _asset(os.path.join('card_bg', n + '.jpg'))
            if os.path.exists(p):
                _CARD_BG[n] = QPixmap(p)
    return _CARD_BG.get(name)


def set_card_bg(name=None, custom=None):
    """设置里换了背景：传一款名字，或者传一张本地图片路径。

    name=None 且 custom=None 表示回到「各卡片按默认分配」。
    """
    global _CARD_BG_PICK, _CARD_BG_CUSTOM, _CARD_BG_CUSTOM_PM
    _CARD_BG_PICK = name if name in CARD_BG_ORDER else None
    _CARD_BG_CUSTOM = custom or None
    _CARD_BG_CUSTOM_PM = None
    if custom:
        pm = QPixmap(custom)
        if not pm.isNull():
            _CARD_BG_CUSTOM_PM = pm
        else:
            _CARD_BG_CUSTOM = None
    _CARD_COVER.clear()


def current_card_bg():
    """当前生效的设置：(选项名, 自定义路径)。"""
    return _CARD_BG_PICK, _CARD_BG_CUSTOM


def _resolve_photo(name):
    """设置里选了统一背景就一律用它；通知条永远用自己的宽幅图。"""
    if name in (None, 'toast'):
        return name
    if _CARD_BG_CUSTOM:
        return '__custom__'
    if _CARD_BG_PICK:
        return _CARD_BG_PICK
    return name


def _blur_qimage(img, radius):
    """给整张图做一次盒式模糊（跑三遍近似高斯），只用于竖卡片的背景层。"""
    img = img.convertToFormat(QImage.Format_ARGB32)
    w, h = img.width(), img.height()
    raw = np.frombuffer(img.bits().asstring(w * h * 4), np.uint8).reshape(h, w, 4)
    out = raw.astype(np.float32)
    for c in range(3):
        v = out[..., c]
        for _ in range(3):
            v = _box_blur(v, radius)
        out[..., c] = v
    out[..., 3] = 255
    res = np.clip(out, 0, 255).astype(np.uint8)
    return QImage(res.tobytes(), w, h, w * 4, QImage.Format_ARGB32).copy()


def _feather_v(pm, pad=30):
    """上下各羽化一段，让"清晰的一条"自然融进模糊底里。"""
    img = pm.toImage().convertToFormat(QImage.Format_ARGB32_Premultiplied)
    h = max(1, img.height())
    t = min(0.45, float(pad) / h)
    p = QPainter(img)
    p.setCompositionMode(QPainter.CompositionMode_DestinationIn)
    g = QLinearGradient(0, 0, 0, h)
    g.setColorAt(0.0, QColor(0, 0, 0, 0))
    g.setColorAt(t, QColor(0, 0, 0, 255))
    g.setColorAt(1.0 - t, QColor(0, 0, 0, 255))
    g.setColorAt(1.0, QColor(0, 0, 0, 0))
    p.fillRect(img.rect(), QBrush(g))
    p.end()
    return QPixmap.fromImage(img)


def _tall_card_photo(src, w, h):
    """竖卡片：整幅画缩进宽度里放中间，上下用它的模糊版铺满。

    否则从 4:3 的横图里只能截出正中间一条，菜单上就剩一只巨大的眼睛。
    """
    sw, sh = src.width(), src.height()
    # 底：按 cover 裁满整张卡片，再糊掉，变成有色彩的氛围而不抢字
    k = max(float(w) / sw, float(h) / sh)
    bg = src.scaled(max(1, int(sw * k + 1)), max(1, int(sh * k + 1)),
                    Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    bg = bg.copy(max(0, (bg.width() - w) // 2), 0, w, h)
    canvas = QPixmap(w, h)
    canvas.fill(Qt.transparent)
    p = QPainter(canvas)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)
    p.drawImage(0, 0, _blur_qimage(bg.toImage(), max(6, int(min(w, h) * 0.07))))
    # 面：按宽度缩放，完整的一张画
    fh = max(1, int(round(sh * float(w) / sw)))
    fg = src.scaled(w, fh, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    fg = _feather_v(fg, pad=max(10, int(fh * 0.16)))
    p.drawPixmap(0, int((h - fh) * 0.42), fg)
    p.end()
    return canvas


def card_photo_cover(name, w, h, right=False):
    """把底图按 cover 规则裁成卡片大小，以画面中心为锚。"""
    if not name or w <= 0 or h <= 0:
        return None
    key = (name, int(w), int(h), bool(right))
    hit = _CARD_COVER.get(key)
    if hit is not None:
        return hit
    src = card_photo(name)
    if src is None or src.isNull():
        return None
    sw, sh = src.width(), src.height()
    if h > w * 1.2 and not right:
        pm = _tall_card_photo(src, int(w), int(h))
        if len(_CARD_COVER) > 48:
            _CARD_COVER.clear()
        _CARD_COVER[key] = pm
        return pm
    k = max(float(w) / sw, float(h) / sh)
    pm = src.scaled(max(1, int(sw * k + 1)), max(1, int(sh * k + 1)),
                    Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    if right:
        x = max(0, pm.width() - int(w))      # 人物在右边，宁可切左边
    else:
        # 竖版卡片（菜单、面板）从 4:3 的横图里只能截中间一条，正中间往往是大特写；
        # 锚点往左挪一点，露出来的是月亮、天际线这些"背景"，脸只留一边
        ax = 0.34 if h > w * 0.9 else 0.5
        x = max(0, int((pm.width() - int(w)) * ax))
    # 纵向锚点略偏上：扁卡片（对话条）裁一条时正好落在脸上，而不是胸口
    y = max(0, int((pm.height() - int(h)) * 0.42))
    pm = pm.copy(x, y, int(w), int(h))
    if len(_CARD_COVER) > 48:
        _CARD_COVER.clear()
    _CARD_COVER[key] = pm
    return pm


def paint_card_photo(p, rect, name, alpha=CARD_PHOTO_ALPHA):
    """把照片压进玻璃里：先按 alpha 铺上去，再罩一层雾蓝把它拉回背景。

    小扁条（对话输入条那种）照片只露一条，所以按面积收一点强度，
    免得一条色带比内容还抢眼。
    """
    raw = name
    name = _resolve_photo(name)
    pm = card_photo_cover(name, int(round(rect.width())), int(round(rect.height())),
                          right=(raw == 'toast'))
    if pm is None:
        return
    area = float(rect.width()) * float(rect.height())
    k = 0.58 + 0.42 * min(1.0, area / 120000.0)
    if area > 150000:
        k *= 0.80                   # 整块大面板：再退一点，字要读得清
    if rect.height() > rect.width() * 1.2:
        k *= 0.80                   # 竖卡片只能截到图中间的大特写，淡一点才当得了背景
    if raw == 'toast':
        k = 1.0                     # 通知条本来就窄，别再加一层灰
    p.save()
    p.setOpacity(max(0.0, min(1.0, alpha * k)))
    p.drawPixmap(int(round(rect.left())), int(round(rect.top())), pm)
    p.setOpacity(1.0)
    veil = QLinearGradient(rect.topLeft(), rect.bottomRight())
    veil.setColorAt(0.0, rgba(GLASS_MID, 26))
    veil.setColorAt(0.55, rgba(GLASS_MID, 44))
    veil.setColorAt(1.0, rgba(GLASS_BOT, 72))
    if raw == 'toast':
        # 左边要放字：从左往右淡出，字永远压在干净的一侧
        veil = QLinearGradient(rect.topLeft(), rect.topRight())
        veil.setColorAt(0.00, rgba(GLASS_BOT, 84))
        veil.setColorAt(0.50, rgba(GLASS_MID, 34))
        veil.setColorAt(1.00, rgba(GLASS_MID, 0))
    p.fillRect(rect, QBrush(veil))
    # 顶上再压一道暗边：标题总是压在照片最亮的那一块上
    cap = QLinearGradient(rect.topLeft(),
                          QPointF(rect.left(), rect.top() + rect.height() * 0.26))
    cap.setColorAt(0.0, rgba(GLASS_BOT, 108))
    cap.setColorAt(1.0, rgba(GLASS_BOT, 0))
    p.fillRect(QRectF(rect.left(), rect.top(), rect.width(), rect.height() * 0.26),
               QBrush(cap))
    p.restore()


def paint_glass(p, rect, radius=22, top_a=248, bot_a=250, photo=None):
    """液态玻璃：雾蓝灰烟熏主体 + 一道斜向暖白折射光 + 内缘高光 / 外缘暗边。"""
    p.save()
    p.setRenderHint(QPainter.Antialiasing, True)
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)

    g = QLinearGradient(rect.topLeft(), rect.bottomRight())
    g.setColorAt(0.0, rgba(GLASS_TOP, top_a))
    g.setColorAt(0.46, rgba(GLASS_MID, top_a + 2))
    g.setColorAt(1.0, rgba(GLASS_BOT, bot_a))
    p.fillPath(path, QBrush(g))

    p.save()
    p.setClipPath(path)
    if photo:
        paint_card_photo(p, rect, photo)
    sheen = QLinearGradient(rect.topLeft(),
                            QPointF(rect.left(), rect.top() + rect.height() * 0.5))
    sheen.setColorAt(0.0, rgba(WARM, 34))
    sheen.setColorAt(1.0, rgba(WARM, 0))
    p.fillRect(rect, QBrush(sheen))

    # 左上斜向的一片镜面光，玻璃才有"被光扫过"的一瞬
    spec = QLinearGradient(rect.topLeft(),
                           QPointF(rect.left() + rect.width() * 0.5,
                                   rect.top() + rect.height() * 0.55))
    spec.setColorAt(0.00, rgba('#FFFFFF', 26))
    spec.setColorAt(0.16, rgba('#FFFFFF', 8))
    spec.setColorAt(0.42, rgba('#FFFFFF', 0))
    p.fillRect(rect, QBrush(spec))

    gloss = QLinearGradient(rect.topLeft(), rect.bottomRight())
    gloss.setColorAt(0.00, rgba(WARM, 0))
    gloss.setColorAt(0.14, rgba(WARM, 22))
    gloss.setColorAt(0.27, rgba(WARM, 4))
    gloss.setColorAt(0.42, rgba(WARM, 0))
    gloss.setColorAt(1.00, rgba(WARM, 0))
    p.fillRect(rect, QBrush(gloss))

    cool = QLinearGradient(rect.topRight(), rect.bottomLeft())
    cool.setColorAt(0.0, rgba('#BBD6F5', 0))
    cool.setColorAt(0.70, rgba('#BBD6F5', 0))
    cool.setColorAt(1.0, rgba('#BBD6F5', 24))
    p.fillRect(rect, QBrush(cool))

    depth = QLinearGradient(QPointF(rect.left(), rect.bottom() - rect.height() * 0.34),
                            rect.bottomLeft())
    depth.setColorAt(0.0, rgba('#132039', 0))
    depth.setColorAt(1.0, rgba('#0E1830', 58))
    p.fillRect(rect, QBrush(depth))

    # 内缘一圈极薄的"厚边"折射：越贴边越亮，玻璃看起来有体积
    if rect.width() > 6 and rect.height() > 6:
        edge = QLinearGradient(QPointF(rect.left(), rect.top()),
                               QPointF(rect.right(), rect.bottom()))
        edge.setColorAt(0.0, rgba('#EAF4FF', 16))
        edge.setColorAt(0.55, rgba('#DCEBFF', 0))
        edge.setColorAt(1.0, rgba('#CFE2FA', 14))
        p.fillRect(rect, QBrush(edge))

    p.fillRect(rect, QBrush(_noise_tile()))
    p.restore()

    inner = QPainterPath()
    inner.addRoundedRect(rect.adjusted(1.0, 1.0, -1.0, -1.0),
                         max(1.0, radius - 1.0), max(1.0, radius - 1.0))
    rim = QLinearGradient(rect.topLeft(), rect.bottomRight())
    rim.setColorAt(0.0, rgba(WARM, 184))
    rim.setColorAt(0.38, rgba('#DCE8F7', 78))
    rim.setColorAt(1.0, rgba('#1A2A44', 72))
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QBrush(rim), 1.3))
    p.drawPath(inner)
    p.setPen(QPen(rgba('#0C1628', 110), 1.0))
    p.drawPath(path)
    hl = QPainterPath()
    hl.moveTo(rect.left() + radius, rect.top() + 1.2)
    hl.lineTo(rect.right() - radius, rect.top() + 1.2)
    # 顶面那一道光从左上打过来：左边最亮，往右慢慢化开
    hg = QLinearGradient(QPointF(rect.left() + radius, 0),
                         QPointF(rect.right() - radius, 0))
    hg.setColorAt(0.0, rgba(WARM, 196))
    hg.setColorAt(0.45, rgba(WARM, 120))
    hg.setColorAt(1.0, rgba(WARM, 54))
    p.setPen(QPen(QBrush(hg), 1.2))
    p.drawPath(hl)
    # 底边内侧承接环境的一点冷反光，玻璃下缘不会糊成一条黑边
    low = QPainterPath()
    low.moveTo(rect.left() + radius, rect.bottom() - 1.4)
    low.lineTo(rect.right() - radius, rect.bottom() - 1.4)
    p.setPen(QPen(rgba(GLASS_EDGE, 62), 1.1))
    p.drawPath(low)
    p.restore()


def paint_pane(p, rect, radius=14, strength=1.0, shadow=True):
    """卡片内部再垫一层薄玻璃：行、分组、胶囊都用它，保证层次是同一套语言。

    strength 控制厚薄：1.0 是分组卡，0.6 左右是列表行，0 就不垫了。
    """
    p.save()
    p.setRenderHint(QPainter.Antialiasing, True)
    if shadow and strength > 0.2:
        draw_shadow(p, rect, radius, spread=8, dy=3,
                    peak=int(32 * min(1.0, strength)))
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)

    g = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    g.setColorAt(0.0, rgba('#FFFFFF', int(56 * strength)))
    g.setColorAt(0.52, rgba('#FFFFFF', int(32 * strength)))
    g.setColorAt(1.0, rgba('#DCE9F8', int(22 * strength)))
    p.fillPath(path, QBrush(g))

    p.save()
    p.setClipPath(path)
    top = QLinearGradient(rect.topLeft(),
                          QPointF(rect.left(), rect.top() + rect.height() * 0.7))
    top.setColorAt(0.0, rgba(WARM, int(26 * strength)))
    top.setColorAt(1.0, rgba(WARM, 0))
    p.fillRect(rect, QBrush(top))
    p.restore()

    rim = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    rim.setColorAt(0.0, rgba(WARM, int(126 * strength)))
    rim.setColorAt(0.45, rgba('#FFFFFF', int(74 * strength)))
    rim.setColorAt(1.0, rgba('#8AA2C2', int(66 * strength)))
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QBrush(rim), 1.0))
    p.drawPath(_inset_path(rect, radius))
    p.restore()


def _inset_path(rect, radius, d=0.5):
    """圆角路径向内收半像素，1px 描边才不会被边缘切掉一半。"""
    q = QPainterPath()
    q.addRoundedRect(rect.adjusted(d, d, -d, -d), max(0.5, radius - d),
                     max(0.5, radius - d))
    return q


def hairline(p, x1, x2, y):
    p.setPen(QPen(rgba('#DCE8F7', 62), 1.0))
    p.drawLine(QPointF(x1, y + 0.5), QPointF(x2, y + 0.5))


# --------------------------------------------------------------- widgets ----
class Button(QWidget):
    """自绘按钮：ghost / quiet / primary / danger，圆角胶囊，无任何原生边框。"""

    clicked = pyqtSignal()

    def __init__(self, text='', kind='ghost', parent=None, h=30, pad=14,
                 px=12, min_w=0, radius=None):
        super().__init__(parent)
        self._text = text
        self._kind = kind
        self._h = h
        self._pad = pad
        self._px = px
        self._min_w = min_w
        self._radius = radius if radius is not None else h / 2.0
        self._hover = False
        self._down = False
        self._font = font(px, QFont.Medium)
        self.setFixedHeight(h)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)
        self.setSizePolicy(self.sizePolicy().horizontalPolicy(),
                           self.sizePolicy().verticalPolicy())

    def sizeHint(self):
        w = text_width(self._font, self._text) + self._pad * 2
        return QSize(max(self._min_w, int(w)), self._h)

    def minimumSizeHint(self):
        return self.sizeHint()

    def setText(self, t):
        self._text = t
        self.updateGeometry()
        self.update()

    def text(self):
        return self._text

    def enterEvent(self, e):
        self._hover = True
        self.update()

    def leaveEvent(self, e):
        self._hover = False
        self._down = False
        self.update()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.isEnabled():
            self._down = True
            self.update()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        was = self._down
        self._down = False
        self.update()
        if was and self.rect().contains(e.pos()) and self.isEnabled():
            self.clicked.emit()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        on = self.isEnabled()
        k = self._kind

        if k in ('primary', 'danger'):
            # danger 只用在删除这类不可撤销的操作上：同一套胶囊，换成暖红
            if k == 'primary':
                top, bot, hov = '#79AEF2', '#4E88DA', ('#8CBEFF', '#5A93E4')
                dn = ('#4C82CC', '#4377BE')
            else:
                top, bot, hov = '#E79088', '#CE6664', ('#F0A199', '#D97570')
                dn = ('#C9786F', '#B25A57')
            g = QLinearGradient(r.topLeft(), r.bottomLeft())
            top, bot = rgba(top, 255 if on else 110), rgba(bot, 255 if on else 110)
            if self._hover and on:
                top, bot = rgba(hov[0], 255), rgba(hov[1], 255)
            if self._down and on:
                top, bot = rgba(dn[0], 255), rgba(dn[1], 255)
            g.setColorAt(0.0, top)
            g.setColorAt(1.0, bot)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(g))
            p.drawRoundedRect(r, self._radius, self._radius)
            p.setPen(QPen(rgba('#FFFFFF', 60), 1.0))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), self._radius - 0.5,
                              self._radius - 0.5)
            # 顶部内高光 + 底部内暗边：胶囊才有厚度，不像一块贴纸
            p.setPen(QPen(rgba('#FFFFFF', 74 if on else 34), 1.1))
            p.drawLine(QPointF(r.left() + self._radius * 0.8, r.top() + 1.4),
                       QPointF(r.right() - self._radius * 0.8, r.top() + 1.4))
            p.setPen(QPen(rgba('#2A1A18' if k != 'primary' else '#12233D', 76), 1.0))
            p.drawLine(QPointF(r.left() + self._radius * 0.8, r.bottom() - 1.4),
                       QPointF(r.right() - self._radius * 0.8, r.bottom() - 1.4))
            color = rgba('#FFFFFF', 255 if on else 150)
        else:
            if k == 'ghost':
                base = 36 if on else 20
                if self._hover and on:
                    base = 68
                if self._down and on:
                    base = 86
                g2 = QLinearGradient(r.topLeft(), r.bottomLeft())
                g2.setColorAt(0.0, rgba('#FFFFFF', min(255, base + 20)))
                g2.setColorAt(1.0, rgba('#E7F0FB', max(0, base - 14)))
                p.setPen(Qt.NoPen)
                p.setBrush(QBrush(g2))
                p.drawRoundedRect(r, self._radius, self._radius)
                if self._hover and on:
                    p.setBrush(rgba(ACCENT, 30))
                    p.drawRoundedRect(r, self._radius, self._radius)
                p.setPen(QPen(rgba('#FFFFFF', 116 if on else 58), 1.0))
                p.setBrush(Qt.NoBrush)
                p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), self._radius - 0.5,
                                  self._radius - 0.5)
                p.setPen(QPen(rgba(WARM, 62 if on else 34), 1.1))
                p.drawLine(QPointF(r.left() + self._radius * 0.8, r.top() + 1.4),
                           QPointF(r.right() - self._radius * 0.8, r.top() + 1.4))
                color = rgba('#FFFFFF' if self._hover else INK, 255 if on else 155)
            else:                                    # quiet
                if self._hover and on:
                    p.setPen(Qt.NoPen)
                    p.setBrush(rgba('#FFFFFF', 24))
                    p.drawRoundedRect(r, self._radius, self._radius)
                color = rgba('#FFFFFF' if self._hover else INK2, 255 if on else 140)

        p.setFont(self._font)
        p.setPen(color)
        p.drawText(r, Qt.AlignCenter, self._text)


class IconButton(QWidget):
    """标题栏里的关闭键：平时只有一个淡淡的 ×，悬停才浮出一层雾。"""

    clicked = pyqtSignal()

    def __init__(self, kind='close', size=28, parent=None):
        super().__init__(parent)
        self._kind = kind
        self._hover = False
        self.setFixedSize(size, size)
        self.setCursor(Qt.PointingHandCursor)

    def enterEvent(self, e):
        self._hover = True
        self.update()

    def leaveEvent(self, e):
        self._hover = False
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.pos()):
            self.clicked.emit()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(self.rect())
        if self._hover:
            p.setPen(Qt.NoPen)
            p.setBrush(rgba('#FFFFFF', 46))
            p.drawEllipse(r.adjusted(1, 1, -1, -1))
        pen = QPen(rgba('#FFFFFF', 238 if self._hover else 178), 1.4)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        c = r.center()
        if self._kind == 'close':
            d = 4.6
            p.drawLine(QPointF(c.x() - d, c.y() - d), QPointF(c.x() + d, c.y() + d))
            p.drawLine(QPointF(c.x() + d, c.y() - d), QPointF(c.x() - d, c.y() + d))
        else:                                        # chevron down
            p.drawLine(QPointF(c.x() - 3.4, c.y() - 1.6), QPointF(c.x(), c.y() + 1.6))
            p.drawLine(QPointF(c.x() + 3.4, c.y() - 1.6), QPointF(c.x(), c.y() + 1.6))


class Toggle(QWidget):
    """iOS 那种开关：轨道是低饱和蓝，圆钮带一点点投影。"""

    toggled = pyqtSignal(bool)

    def __init__(self, on=False, parent=None):
        super().__init__(parent)
        self._on = bool(on)
        self._t = 1.0 if on else 0.0
        self.setFixedSize(38, 22)
        self.setCursor(Qt.PointingHandCursor)
        self._anim = QPropertyAnimation(self, b'knob', self)
        self._anim.setDuration(170)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def get_knob(self):
        return self._t

    def set_knob(self, v):
        self._t = max(0.0, min(1.0, float(v)))
        self.update()

    knob = pyqtProperty(float, fget=get_knob, fset=set_knob)

    def is_on(self):
        return self._on

    def set_on(self, on, emit=False):
        on = bool(on)
        if on == self._on:
            return
        self._on = on
        self._anim.stop()
        if not self.isVisible():
            self.set_knob(1.0 if on else 0.0)
        else:
            self._anim.setStartValue(self._t)
            self._anim.setEndValue(1.0 if on else 0.0)
            self._anim.start()
        if emit:
            self.toggled.emit(on)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.pos()):
            self.set_on(not self._on, emit=True)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        track = QRectF(r.left(), r.center().y() - 9, r.width(), 18)
        off = QColor('#7E8EA6')
        on = QColor('#6FA6EA')
        mix = QColor(
            int(off.red() + (on.red() - off.red()) * self._t),
            int(off.green() + (on.green() - off.green()) * self._t),
            int(off.blue() + (on.blue() - off.blue()) * self._t),
            int(148 + 104 * self._t))
        g = QLinearGradient(track.topLeft(), track.bottomLeft())
        g.setColorAt(0.0, QColor(mix.red(), mix.green(), mix.blue(), min(255, mix.alpha() - 18)))
        g.setColorAt(1.0, mix)
        p.setPen(QPen(rgba('#FFFFFF', 88), 1.0))
        p.setBrush(QBrush(g))
        p.drawRoundedRect(track, 9, 9)
        # 轨道上沿一道内阴影，开关看起来是凹进去的
        p.setPen(QPen(rgba('#0A1526', 70), 1.0))
        p.drawLine(QPointF(track.left() + 9, track.top() + 1.2),
                   QPointF(track.right() - 9, track.top() + 1.2))
        d = 16.0
        x = 2 + (track.width() - d - 4) * self._t
        knob = QRectF(x, track.center().y() - d / 2 + 0.6, d, d)
        p.setPen(Qt.NoPen)
        p.setBrush(rgba('#081426', 92))
        p.drawEllipse(knob.adjusted(-0.4, 1.2, 0.4, 1.6))
        p.setBrush(rgba('#FFFFFF', 248))
        p.drawEllipse(knob)
        p.setPen(QPen(rgba('#FFFFFF', 132), 0.8))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(knob)


class Check(QWidget):
    """任务列表的勾选框：空环是雾白细边，勾上变成强调蓝的实心圆角块 + 白勾。"""

    toggled = pyqtSignal(bool)

    def __init__(self, on=False, size=20, parent=None):
        super().__init__(parent)
        self._on = bool(on)
        self._hover = False
        self.setFixedSize(size, size)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)

    def is_on(self):
        return self._on

    def set_on(self, on, emit=False):
        on = bool(on)
        if on == self._on:
            return
        self._on = on
        self.update()
        if emit:
            self.toggled.emit(on)

    def enterEvent(self, e):
        self._hover = True
        self.update()

    def leaveEvent(self, e):
        self._hover = False
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.pos()):
            self.set_on(not self._on, emit=True)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(1.4, 1.4, -1.4, -1.4)
        if self._on:
            g = QLinearGradient(r.topLeft(), r.bottomLeft())
            g.setColorAt(0.0, rgba('#A6CBF7', 255 if self.isEnabled() else 150))
            g.setColorAt(1.0, rgba('#4E88DA', 255 if self.isEnabled() else 150))
            p.setPen(QPen(rgba('#FFFFFF', 96), 1.0))
            p.setBrush(QBrush(g))
            p.drawRoundedRect(r, 6.0, 6.0)
            p.setPen(QPen(rgba('#FFFFFF', 82), 1.0))
            p.drawLine(QPointF(r.left() + 5, r.top() + 1.4),
                       QPointF(r.right() - 5, r.top() + 1.4))
            pen = QPen(rgba('#FFFFFF', 245 if self.isEnabled() else 150), 1.9)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            c = r.center()
            p.drawLine(QPointF(r.left() + r.width() * 0.25, c.y() + 0.8),
                       QPointF(c.x() - 1.2, r.bottom() - r.height() * 0.26))
            p.drawLine(QPointF(c.x() - 1.2, r.bottom() - r.height() * 0.26),
                       QPointF(r.right() - r.width() * 0.24, r.top() + r.height() * 0.28))
        else:
            # 空勾选框：暗一点的内芯 + 上暗下亮的内缘，看着是凹进去的
            g = QLinearGradient(r.topLeft(), r.bottomLeft())
            g.setColorAt(0.0, rgba('#0E1B31', 84 if self._hover else 60))
            g.setColorAt(1.0, rgba('#FFFFFF', 34 if self._hover else 20))
            p.setPen(QPen(rgba('#FFFFFF', 196 if self._hover else 136), 1.1))
            p.setBrush(QBrush(g))
            p.drawRoundedRect(r, 6.0, 6.0)
            p.setPen(QPen(rgba('#FFFFFF', 92 if self._hover else 58), 1.0))
            p.drawLine(QPointF(r.left() + 4, r.bottom() - 1.4),
                       QPointF(r.right() - 4, r.bottom() - 1.4))


class RadioRow(QWidget):
    """自绘单选行：左侧细环，选中时环变蓝并填一个小点。"""

    clicked = pyqtSignal()

    def __init__(self, title, desc='', parent=None, gap=6):
        super().__init__(parent)
        self._title = title
        self._desc = desc
        self._on = False
        self._hover = False
        self._gap = gap
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(48 if desc else 32)
        self.setAttribute(Qt.WA_Hover, True)

    def set_checked(self, on):
        self._on = bool(on)
        self.update()

    def is_checked(self):
        return self._on

    def enterEvent(self, e):
        self._hover = True
        self.update()

    def leaveEvent(self, e):
        self._hover = False
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.pos()):
            self.clicked.emit()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        r = QRectF(self.rect())
        if self._hover:
            p.setPen(Qt.NoPen)
            p.setBrush(rgba('#FFFFFF', 26))
            p.drawRoundedRect(r.adjusted(0, 1, 0, -1), 9, 9)
        cx, cy = r.left() + 9, r.top() + 15
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(rgba(ACCENT if self._on else HAIR, 235 if self._on else 130), 1.4))
        p.drawEllipse(QPointF(cx, cy), 6.6, 6.6)
        if self._on:
            p.setPen(Qt.NoPen)
            p.setBrush(rgba(ACCENT, 255))
            p.drawEllipse(QPointF(cx, cy), 3.1, 3.1)
        p.setFont(font(13, QFont.Medium if self._on else QFont.Normal))
        p.setPen(rgba(INK if self._on else INK2, 255))
        tw = r.width() - 26
        p.drawText(QRectF(r.left() + 24, r.top(), tw, 30),
                   Qt.AlignLeft | Qt.AlignVCenter, self._title)
        if self._desc:
            p.setFont(font(11))
            p.setPen(rgba(INK2, 218))
            p.drawText(QRectF(r.left() + 24, r.top() + 26, tw, 18),
                       Qt.AlignLeft | Qt.AlignVCenter, self._desc)


class Select(QWidget):
    """自绘下拉：胶囊 + 小箭头，展开的是自己的玻璃列表，不是系统弹出框。"""

    changed = pyqtSignal(object)

    def __init__(self, options, index=0, parent=None, w=0, h=30, px=12):
        super().__init__(parent)
        self._options = list(options)                 # [(label, data)]
        self._index = max(0, min(index, len(self._options) - 1))
        self._h = h
        self._font = font(px, QFont.Normal)
        self._hover = False
        self._pop = None
        if w:
            self.setFixedWidth(w)
        self.setFixedHeight(h)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)

    def sizeHint(self):
        w = max(text_width(self._font, l) for l, _d in self._options) + 40
        return QSize(int(w), self._h)

    def current_data(self):
        return self._options[self._index][1]

    def current_text(self):
        return self._options[self._index][0]

    def set_index(self, i, emit=False):
        i = max(0, min(int(i), len(self._options) - 1))
        if i == self._index:
            return
        self._index = i
        self.update()
        if emit:
            self.changed.emit(self.current_data())

    def find_data(self, data):
        for i, (_l, d) in enumerate(self._options):
            if d == data:
                return i
        return -1

    def enterEvent(self, e):
        self._hover = True
        self.update()

    def leaveEvent(self, e):
        self._hover = False
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.pos()):
            self._open()

    def _open(self):
        pop = PopupList([l for l, _d in self._options], self._index, self,
                          width=self.width(), max_rows=10)
        pop.chosen.connect(lambda i: self._pick(i))
        self._pop = pop
        pos = self.mapToGlobal(QPoint(0, self.height() - 4))
        pop.popup(pos, above_if_needed=True)

    def _pick(self, i):
        self.set_index(i, emit=True)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QPen(rgba('#FFFFFF', 118 if self._hover else 84), 1.0))
        p.setBrush(rgba('#FFFFFF', 56 if self._hover else 30))
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        p.setFont(self._font)
        p.setPen(rgba(INK, 255))
        p.drawText(r.adjusted(12, 0, -22, 0), Qt.AlignLeft | Qt.AlignVCenter,
                   self.current_text())
        p.setPen(QPen(rgba('#FFFFFF', 196), 1.3))
        p.setBrush(Qt.NoBrush)
        c = QPointF(r.right() - 13, r.center().y())
        p.drawLine(QPointF(c.x() - 3.2, c.y() - 1.4), QPointF(c.x(), c.y() + 1.4))
        p.drawLine(QPointF(c.x() + 3.2, c.y() - 1.4), QPointF(c.x(), c.y() + 1.4))


class PopupList(QWidget):
    """Select 展开的玻璃列表：选项多时限高 + 滚轮翻页，仍是全自绘。"""

    chosen = pyqtSignal(int)

    def __init__(self, labels, index, parent=None, width=110, max_rows=10):
        super().__init__(None, Qt.Popup | Qt.FramelessWindowHint |
                         Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self._labels = list(labels)
        self._index = index
        self._hover = index
        self._w = max(width, 108)
        self._m = 16
        self._row = 28
        self._visible = min(max(1, max_rows), len(self._labels))
        self._scroll = 0
        if self._index >= self._visible:
            self._scroll = min(self._index - self._visible + 1,
                               max(0, len(self._labels) - self._visible))
        self.resize(self._w + self._m * 2,
                    self._row * self._visible + 12 + self._m * 2)
        self.setMouseTracking(True)

    def row_rect(self, i):
        return QRectF(self._m + 6, self._m + 6 + (i - self._scroll) * self._row,
                      self._w - 12, self._row)

    def _visible_range(self):
        return range(self._scroll, min(len(self._labels), self._scroll + self._visible))

    def popup(self, gpos, above_if_needed=False):
        scr = QApplication.screenAt(gpos) or QApplication.primaryScreen()
        av = scr.availableGeometry()
        x, y = gpos.x() - self._m, gpos.y() - self._m
        if above_if_needed and y + self.height() > av.bottom() - 4:
            y = gpos.y() - self._m - self.height() + 4
        x = max(av.left() + 2, min(x, av.right() - self.width() - 2))
        y = max(av.top() + 2, min(y, av.bottom() - self.height() - 4))
        self.move(x, y)
        self.show()
        self.raise_()
        self.grabKeyboard()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        r = QRectF(self._m, self._m, self._w, self.height() - self._m * 2)
        draw_liquid_shadow(p, r, 14)
        paint_glass(p, r, 14)
        clip = QRectF(self._m + 3, self._m + 3, self._w - 6,
                      self.height() - self._m * 2 - 6)
        p.save()
        p.setClipRect(clip)
        for i in self._visible_range():
            rr = self.row_rect(i)
            if i == self._hover:
                p.setPen(Qt.NoPen)
                p.setBrush(rgba('#FFFFFF', 36))
                p.drawRoundedRect(rr, 8, 8)
            p.setFont(font(12, QFont.Medium if i == self._index else QFont.Normal))
            p.setPen(rgba('#FFFFFF' if i == self._index else INK, 255))
            p.drawText(rr.adjusted(10, 0, -8, 0), Qt.AlignLeft | Qt.AlignVCenter,
                       self._labels[i])
            if i == self._index:
                p.setBrush(rgba(ACCENT, 255))
                p.setPen(Qt.NoPen)
                p.drawEllipse(QPointF(rr.right() - 10, rr.center().y()), 2.6, 2.6)
        p.restore()
        if len(self._labels) > self._visible:
            track = QRectF(self._m + self._w - 7, self._m + 8, 3,
                           self.height() - self._m * 2 - 16)
            p.setPen(Qt.NoPen)
            p.setBrush(rgba('#FFFFFF', 36))
            p.drawRoundedRect(track, 1.5, 1.5)
            total = len(self._labels)
            hh = max(16.0, track.height() * self._visible / total)
            ty = track.top() + (track.height() - hh) * (
                self._scroll / max(1, total - self._visible))
            p.setBrush(rgba('#FFFFFF', 148))
            p.drawRoundedRect(QRectF(track.left(), ty, 3, hh), 1.5, 1.5)

    def _row_at(self, pos):
        for i in self._visible_range():
            if self.row_rect(i).contains(pos):
                return i
        return -1

    def mouseMoveEvent(self, e):
        i = self._row_at(e.pos())
        if i != self._hover:
            self._hover = i
            self.update()

    def mouseReleaseEvent(self, e):
        i = self._row_at(e.pos())
        if i >= 0:
            self.chosen.emit(i)
        self.close()

    def wheelEvent(self, e):
        if len(self._labels) <= self._visible:
            return
        step = 3 if e.angleDelta().y() < 0 else -3
        self._scroll = max(0, min(len(self._labels) - self._visible,
                                  self._scroll + step))
        self.update()

    def leaveEvent(self, e):
        self._hover = -1
        self.update()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.close()
        elif e.key() in (Qt.Key_Down, Qt.Key_Up):
            d = 1 if e.key() == Qt.Key_Down else -1
            self._hover = (self._hover + d) % len(self._labels)
            if self._hover < self._scroll:
                self._scroll = self._hover
            elif self._hover >= self._scroll + self._visible:
                self._scroll = self._hover - self._visible + 1
            self.update()
        elif e.key() in (Qt.Key_Return, Qt.Key_Enter):
            if self._hover >= 0:
                self.chosen.emit(self._hover)
            self.close()
        else:
            super().keyPressEvent(e)


class Section(QWidget):
    """面板里的分组卡：一层薄玻璃 + 投影 + 发丝分隔，标题像一枚小标签。"""

    def __init__(self, title, parent=None, pad=(16, 14, 16, 16)):
        super().__init__(parent)
        self._title = title
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(pad[0], 36, pad[2], pad[3] - 2)
        self.body.setSpacing(8)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        draw_shadow(p, r, 16, spread=16, dy=8, peak=46)
        paint_pane(p, r, 16, 1.2, shadow=False)
        # 标题前一枚小小的雾蓝标记 + 右侧渐隐分隔线，和列表里的分组标题同一套写法
        p.setPen(Qt.NoPen)
        p.setBrush(rgba(ACCENT, 176))
        p.drawRoundedRect(QRectF(r.left() + 16, r.top() + 15, 2.6, 11), 1.3, 1.3)
        p.setFont(font(11, QFont.Medium, 1.4))
        p.setPen(rgba(INK, 244))
        p.drawText(QRectF(r.left() + 26, r.top() + 12, r.width() - 42, 16),
                   Qt.AlignLeft | Qt.AlignVCenter, self._title)
        sep = QLinearGradient(QPointF(r.left() + 16, 0), QPointF(r.right() - 16, 0))
        sep.setColorAt(0.0, rgba('#DCE8F7', 46))
        sep.setColorAt(0.75, rgba('#DCE8F7', 22))
        sep.setColorAt(1.0, rgba('#DCE8F7', 0))
        p.setPen(QPen(QBrush(sep), 1.0))
        p.drawLine(QPointF(r.left() + 16, r.top() + 33),
                   QPointF(r.right() - 16, r.top() + 33))


class Segments(QWidget):
    """一排胶囊单选：样式跟菜单里的 chips 一致，用于外观设置的三档。"""

    changed = pyqtSignal(str)

    def __init__(self, items, value=None, parent=None, h=30, gap=8, min_w=54):
        super().__init__(parent)
        self._items = [(k, l) for k, l in items]
        self._value = value if value is not None else (self._items[0][0] if items else None)
        self._hover = None
        self._h = h
        self._gap = gap
        self._min_w = min_w
        self.setFixedHeight(h + 2)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)
        self.setMouseTracking(True)
        f = font(12)
        need = sum(max(min_w, text_width(f, l) + 26) for _k, l in self._items)
        need += gap * max(0, len(self._items) - 1)
        self.setMinimumWidth(need)

    def value(self):
        return self._value

    def set_value(self, v, emit=False):
        if v == self._value:
            return
        if v not in [k for k, _ in self._items]:
            return
        self._value = v
        self.update()
        if emit:
            self.changed.emit(v)

    def _rects(self):
        out = []
        n = len(self._items)
        if not n:
            return out
        w = (self.width() - self._gap * (n - 1)) / float(n)
        x = 0.0
        for k, label in self._items:
            out.append((k, label, QRectF(x, 0.0, w, float(self._h))))
            x += w + self._gap
        return out

    def _hit(self, pos):
        pt = QPointF(pos.x(), pos.y())
        for k, _l, r in self._rects():
            if r.contains(pt):
                return k
        return None

    def enterEvent(self, e):
        super().enterEvent(e)

    def mouseMoveEvent(self, e):
        k = self._hit(e.pos())
        if k != self._hover:
            self._hover = k
            self.update()

    def leaveEvent(self, e):
        self._hover = None
        self.update()

    def mouseReleaseEvent(self, e):
        k = self._hit(e.pos())
        if e.button() == Qt.LeftButton and k:
            self.set_value(k, emit=True)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        for k, label, r in self._rects():
            on = k == self._value
            hov = k == self._hover
            cg = QLinearGradient(r.topLeft(), r.bottomLeft())
            if on:
                cg.setColorAt(0.0, rgba('#A8CBF7', 168))
                cg.setColorAt(1.0, rgba('#5E93DA', 128))
                p.setPen(QPen(rgba('#DBEBFF', 180), 1.1))
            elif hov:
                cg.setColorAt(0.0, rgba('#FFFFFF', 74))
                cg.setColorAt(1.0, rgba('#FFFFFF', 42))
                p.setPen(QPen(rgba('#FFFFFF', 132), 1.0))
            else:
                cg.setColorAt(0.0, rgba('#FFFFFF', 40))
                cg.setColorAt(1.0, rgba('#DCE9F8', 18))
                p.setPen(QPen(rgba('#FFFFFF', 62), 1.0))
            p.setBrush(QBrush(cg))
            rr = r.height() / 2.0
            p.drawRoundedRect(r, rr, rr)
            p.setPen(QPen(rgba(WARM, 74 if on else 44), 1.0))
            p.drawLine(QPointF(r.left() + 12, r.top() + 1.2),
                       QPointF(r.right() - 12, r.top() + 1.2))
            p.setFont(font(12, QFont.Medium if on else QFont.Normal))
            p.setPen(rgba('#FFFFFF' if on else (INK if hov else INK2), 255))
            p.drawText(r, Qt.AlignCenter, label)


class Thumb(QWidget):
    """背景小样：圆角裁切的图 + 名字，选中时亮边加一枚小勾。"""

    clicked = pyqtSignal(str)

    def __init__(self, key, text, pixmap=None, parent=None, w=76, h=68):
        super().__init__(parent)
        self._key = key
        self._text = text
        self._pm = pixmap
        self._on = False
        self._hover = False
        self._img = QRectF(0, 0, w, h)
        self.setFixedSize(w, h)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)
        self.setMouseTracking(True)
        self.setToolTip(text)

    def key(self):
        return self._key

    def set_on(self, on):
        on = bool(on)
        if on != self._on:
            self._on = on
            self.update()

    def set_pixmap(self, pm):
        self._pm = pm
        self.update()

    def _cover(self):
        """把原图 cover 到缩略框里，别把 4:3 的图压扁。"""
        pm = self._pm
        if pm is None or pm.isNull():
            return None
        w, h = int(self._img.width()), int(self._img.height())
        k = max(float(w) / pm.width(), float(h) / pm.height())
        s = pm.scaled(max(1, int(pm.width() * k + 1)),
                      max(1, int(pm.height() * k + 1)),
                      Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        # 小样偏上看：月亮、星空这些"认得出是哪张"的东西都在画面上半部分
        return s.copy(max(0, (s.width() - w) // 2),
                      max(0, int((s.height() - h) * 0.30)), w, h)

    def enterEvent(self, e):
        self._hover = True
        self.update()

    def leaveEvent(self, e):
        self._hover = False
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self._img.adjusted(-2, -2, 2, 6).contains(
                QPointF(e.pos().x(), e.pos().y())):
            self.clicked.emit(self._key)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        r = self._img
        path = QPainterPath()
        path.addRoundedRect(r, 10, 10)

        p.save()
        p.setClipPath(path)
        pm = self._cover()
        if pm is not None:
            p.drawPixmap(int(r.left()), int(r.top()), pm)
        else:
            p.fillRect(r, QBrush(rgba(GLASS_MID, 180)))
        # 统一压一层雾蓝，小样跟真卡片看起来是同一种材质
        p.fillRect(r, QBrush(rgba(GLASS_MID, 34 if self._on else 62)))
        p.restore()

        if self._on:
            p.setPen(QPen(rgba('#CDE4FF', 232), 1.6))
        elif self._hover:
            p.setPen(QPen(rgba('#FFFFFF', 170), 1.2))
        else:
            p.setPen(QPen(rgba('#FFFFFF', 72), 1.0))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(r.adjusted(0.6, 0.6, -0.6, -0.6), 10, 10)

        if self._on:
            cx, cy = r.right() - 11, r.top() + 11
            p.setPen(Qt.NoPen)
            p.setBrush(rgba('#8CB9EF', 236))
            p.drawEllipse(QPointF(cx, cy), 7.4, 7.4)
            pen = QPen(rgba('#FFFFFF', 250), 1.7)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawLine(QPointF(cx - 3.2, cy + 0.2), QPointF(cx - 1.0, cy + 2.6))
            p.drawLine(QPointF(cx - 1.0, cy + 2.6), QPointF(cx + 3.4, cy - 2.6))

        # 名字压在图上：底下一道深色渐变，浅色的字才不会飘
        band = QRectF(r.left(), r.bottom() - 22, r.width(), 22)
        bg = QLinearGradient(band.topLeft(), band.bottomLeft())
        bg.setColorAt(0.0, rgba(GLASS_BOT, 0))
        bg.setColorAt(1.0, rgba(GLASS_BOT, 176))
        p.save()
        clip = QPainterPath()
        clip.addRoundedRect(r, 10, 10)
        p.setClipPath(clip)
        p.fillRect(band, QBrush(bg))
        p.restore()
        p.setFont(font(11))
        p.setPen(rgba('#FFFFFF' if self._on else INK, 250))
        p.drawText(QRectF(r.left(), r.bottom() - 20, r.width(), 17),
                   Qt.AlignCenter, self._text)


class Stepper(QWidget):
    """一根细长的 −  值  + ：百分比、倍率这类连续数值用它调，比滑块好点准。"""

    changed = pyqtSignal(float)

    def __init__(self, value=1.0, lo=0.0, hi=3.0, step=0.5, parent=None,
                 w=104, h=24, fmt='{:.1f}×', px=11):
        super().__init__(parent)
        self._lo, self._hi, self._step = float(lo), float(hi), float(step)
        self._fmt = fmt
        self._v = self._snap(value)
        self._hover = None
        self._f = font(px, QFont.Medium)
        self.setFixedHeight(h)
        self.setMinimumWidth(w)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)
        self.setMouseTracking(True)

    def _snap(self, v):
        v = max(self._lo, min(self._hi, float(v)))
        n = round((v - self._lo) / self._step)
        return round(self._lo + n * self._step, 4)

    def value(self):
        return self._v

    def set_value(self, v, emit=False):
        nv = self._snap(v)
        if abs(nv - self._v) < 1e-6:
            return
        self._v = nv
        self.update()
        if emit:
            self.changed.emit(self._v)

    def _zone(self, pos):
        if pos.x() <= 24:
            return -1
        if pos.x() >= self.width() - 24:
            return 1
        return 0

    def mouseMoveEvent(self, e):
        z = self._zone(e.pos())
        if z != self._hover:
            self._hover = z
            self.update()

    def leaveEvent(self, e):
        self._hover = None
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        z = self._zone(e.pos())
        if z:
            self.set_value(self._v + z * self._step, emit=True)

    def wheelEvent(self, e):
        d = 1 if e.angleDelta().y() > 0 else -1
        self.set_value(self._v + d * self._step, emit=True)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        r = QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0)
        rad = r.height() / 2.0
        g = QLinearGradient(r.topLeft(), r.bottomLeft())
        g.setColorAt(0.0, rgba('#FFFFFF', 34))
        g.setColorAt(1.0, rgba('#DCE9F8', 14))
        p.setPen(QPen(rgba('#FFFFFF', 54), 1.0))
        p.setBrush(QBrush(g))
        p.drawRoundedRect(r, rad, rad)

        # 两端是加减区，悬停时那半边亮一下，看得出能点
        if self._hover:
            z = -1 if self._hover < 0 else 1
            side = QRectF(r.left() + 1, r.top() + 1,
                          26 if z < 0 else 26, r.height() - 2)
            if z > 0:
                side.moveLeft(r.right() - 27)
            p.setPen(Qt.NoPen)
            p.setBrush(rgba('#FFFFFF', 46))
            p.drawRoundedRect(side, rad - 1, rad - 1)

        pen = QPen(rgba(INK2, 232), 1.3)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        cy = r.center().y()
        lx, rx = r.left() + 13, r.right() - 13
        p.drawLine(QPointF(lx - 3.6, cy), QPointF(lx + 3.6, cy))
        p.drawLine(QPointF(rx - 3.6, cy), QPointF(rx + 3.6, cy))
        p.drawLine(QPointF(rx, cy - 3.6), QPointF(rx, cy + 3.6))

        p.setFont(self._f)
        p.setPen(rgba(INK if self._v > 0 else INK3, 250))
        p.drawText(QRectF(r.left() + 26, r.top(), r.width() - 52, r.height()),
                   Qt.AlignCenter, self._fmt.format(self._v))


class Field(QLineEdit):
    """输入框：内嵌在玻璃里的一片更亮的雾，聚焦才浮出蓝色细边。"""

    def __init__(self, parent=None, px=12, h=32, radius=10):
        super().__init__(parent)
        self.setFont(font(px))
        self.setFixedHeight(h)
        self.setStyleSheet(
            "QLineEdit{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,"
            "stop:0 rgba(10,20,38,96),stop:1 rgba(28,44,66,58));"
            "border:1px solid rgba(12,22,40,120);border-radius:%dpx;"
            "padding:0 10px;color:%s;selection-background-color:rgba(140,185,239,150);}"
            "QLineEdit:focus{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,"
            "stop:0 rgba(10,20,38,124),stop:1 rgba(34,54,82,84));"
            "border:1px solid rgba(140,185,239,186);}" % (radius, INK))
        pal = self.palette()
        pal.setColor(QPalette.PlaceholderText, rgba('#C6D2E2', 178))
        self.setPalette(pal)


class Note(QPlainTextEdit):
    """备忘录正文：无边框滚动条，全部自绘，不带系统控件的样子。"""

    def __init__(self, parent=None, px=13):
        super().__init__(parent)
        self.setFont(font(px))
        self.setStyleSheet(
            "QPlainTextEdit{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,"
            "stop:0 rgba(10,20,38,96),stop:1 rgba(28,44,66,58));"
            "border:1px solid rgba(12,22,40,120);border-radius:14px;"
            "padding:10px 12px;color:%s;"
            "selection-background-color:rgba(140,185,239,150);}"
            "QPlainTextEdit:focus{border:1px solid rgba(140,185,239,170);"
            "background:qlineargradient(x1:0,y1:0,x2:0,y2:1,"
            "stop:0 rgba(10,20,38,124),stop:1 rgba(34,54,82,84));}"
            "QScrollBar:vertical{width:7px;margin:8px 2px 8px 0;background:transparent;}"
            "QScrollBar::handle:vertical{background:rgba(200,216,236,92);"
            "border-radius:3px;min-height:30px;}"
            "QScrollBar::handle:vertical:hover{background:rgba(220,232,248,158);}"
            "QScrollBar::add-line,QScrollBar::sub-line{height:0;width:0;}"
            "QScrollBar::add-page,QScrollBar::sub-page{background:transparent;}"
            "QScrollBar:horizontal{height:0px;}" % INK)
        pal = self.palette()
        pal.setColor(QPalette.PlaceholderText, rgba('#C6D2E2', 178))
        self.setPalette(pal)


class GlassWindow(QWidget):
    """所有面板的底座：无边框、透明、自带柔光投影与标题行。"""

    M = 30                      # 留给投影的边距

    def __init__(self, title='', subtitle='', ontop=True, width=None,
                 radius=22, parent=None, photo='wall'):
        super().__init__(parent)
        self._ontop = bool(ontop)
        self._radius = radius
        self._photo = photo          # 卡片玻璃背后那张图的名字
        self._drag = None
        self._fade = None
        self._faded_once = False
        self._drag_targets = []
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self._apply_flags()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(self.M, self.M, self.M, self.M)
        self.card = QWidget(self)
        outer.addWidget(self.card)
        self.body = QVBoxLayout(self.card)
        self.body.setContentsMargins(24, 20, 24, 22)
        self.body.setSpacing(12)

        if title:
            self.body.addWidget(self._build_header(title, subtitle))
        if width:
            self.setFixedWidth(int(width) + self.M * 2)

    # -- header ------------------------------------------------------------
    def _build_header(self, title, subtitle):
        row = QWidget(self.card)
        row.setFixedHeight(46 if subtitle else 30)
        v = QVBoxLayout(row)
        v.setContentsMargins(0, 1, 0, 0)
        v.setSpacing(4)
        h = QHBoxLayout()
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(8)
        t = QLabel(title)
        t.setFont(font(16, QFont.DemiBold))
        t.setStyleSheet('color:%s;background:transparent;' % INK)
        h.addWidget(t)
        h.addStretch(1)
        self.close_btn = IconButton('close', 28, row)
        self.close_btn.clicked.connect(self.close)
        h.addWidget(self.close_btn, 0, Qt.AlignTop)
        v.addLayout(h)
        if subtitle:
            s = QLabel(subtitle)
            s.setFont(font(11))
            s.setStyleSheet('color:%s;background:transparent;' % INK3)
            s.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            v.addWidget(s)
        for w in (t, row):
            w.setAttribute(Qt.WA_TransparentForMouseEvents, w is t)
        self._drag_targets = [row, t] + ([s] if subtitle else [])
        for w in self._drag_targets:
            w.installEventFilter(self)
        self.title_label = t
        self.subtitle_label = s if subtitle else None
        return row

    def set_subtitle(self, text):
        if getattr(self, 'subtitle_label', None):
            self.subtitle_label.setText(text)

    # -- window plumbing ---------------------------------------------------
    def _apply_flags(self):
        flags = Qt.FramelessWindowHint | Qt.Tool | Qt.NoDropShadowWindowHint
        if self._ontop:
            flags |= Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)

    def sync_ontop(self, on):
        was = self.isVisible()
        self._ontop = bool(on)
        self._apply_flags()
        if was:
            self.show()
            self.raise_()

    def showEvent(self, e):
        super().showEvent(e)
        if not self._faded_once:
            self._faded_once = True
            self.setWindowOpacity(0.0)
            self._fade = QPropertyAnimation(self, b'windowOpacity', self)
            self._fade.setDuration(190)
            self._fade.setStartValue(0.0)
            self._fade.setEndValue(1.0)
            self._fade.setEasingCurve(QEasingCurve.OutCubic)
            self._fade.start()

    def eventFilter(self, obj, ev):
        if obj in self._drag_targets:
            if ev.type() == QEvent.MouseButtonPress and ev.button() == Qt.LeftButton:
                self._drag = ev.globalPos() - self.frameGeometry().topLeft()
                return True
            if ev.type() == QEvent.MouseMove and self._drag is not None:
                self.move(ev.globalPos() - self._drag)
                return True
            if ev.type() == QEvent.MouseButtonRelease:
                self._drag = None
                return True
        return super().eventFilter(obj, ev)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(e)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(self.M, self.M, -self.M, -self.M)
        draw_liquid_shadow(p, r, self._radius, heavy=True)
        # 外缘一圈冷光：玻璃把桌面的一点光晕带了出来，边界更"湿"
        p.setPen(QPen(rgba(GLASS_EDGE, 26), 1.8))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(r.adjusted(-1.8, -1.8, 1.8, 1.8),
                          self._radius + 1.8, self._radius + 1.8)
        paint_glass(p, r, self._radius, photo=self._photo)

    def center_on(self, ref=None, dy=-20):
        g = QApplication.primaryScreen().availableGeometry()
        self.adjustSize()
        self.move(g.center().x() - self.width() // 2,
                  g.center().y() - self.height() // 2 + dy)


# ------------------------------------------------------------------ menu ----
class MenuCard(QWidget):
    """右键 / 托盘菜单：一张玻璃卡，用胶囊标签代替原生影子菜单与子菜单。"""

    chosen = pyqtSignal(str)

    def __init__(self, spec, width=254, parent=None):
        # 不用 Qt.Popup：Popup 会抓走鼠标，点击旁边任何窗口（包括面板右上角的 ×）
        # 第一次都被它吃掉，只用来关菜单本身，看着就是「点了没反应」。
        # 改成普通置顶小窗，靠全局事件过滤器自己判断点到了外面。
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint |
                         Qt.NoDropShadowWindowHint | Qt.WindowStaysOnTopHint)
        self._photo = 'wall'
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setMouseTracking(True)
        self._spec = spec
        self._w = width
        self._m = 24
        self._rows = []                 # 绘制用行表，_build 一次算好
        self._hits = []                 # [(key, rect)]
        self._hover = None
        self._down = None
        self._chip_font = font(12)
        self._item_font = font(13)
        self._label_font = font(11, QFont.Medium, 1.0)
        self._build()
        self.resize(self._w + self._m * 2, int(self._content_h + self._m * 2))
        self.setFocusPolicy(Qt.StrongFocus)

    # -- geometry ----------------------------------------------------------
    def _build(self):
        pad = 12
        x0 = self._m + pad
        usable = self._w - pad * 2
        y = self._m + 10
        rows, hits = [], []
        for sec in self._spec:
            kind = sec[0]
            if kind == 'header':
                rows.append(('header', QRectF(x0, y, usable, 24), sec[1],
                             sec[2] if len(sec) > 2 else ''))
                y += 24
            elif kind == 'label':
                rows.append(('label', QRectF(x0, y + 5, usable, 20), sec[1]))
                y += 25
            elif kind == 'chips':
                row_y = y + 5
                row_h = 31
                x = x0
                for key, label, on in sec[1]:
                    cw = max(50, int(text_width(self._chip_font, label)) + 26)
                    if x > x0 and x + cw > x0 + usable:
                        x = x0
                        row_y += row_h
                    cr = QRectF(x, row_y, cw, 27)
                    rows.append(('chip', cr, key, label, on))
                    hits.append((key, cr))
                    x += cw + 7
                y = row_y + row_h + 3
            elif kind == 'item':
                _k, key, label, checked, hint = sec
                ir = QRectF(x0, y, usable, 34)
                rows.append(('item', ir, key, label, checked, hint))
                hits.append((key, ir))
                y += 34
            elif kind == 'sep':
                rows.append(('sep', QRectF(x0, y + 7, usable, 1)))
                y += 15
        self._rows = rows
        self._hits = hits
        self._content_h = y - self._m + 9

    def _hit_at(self, pos):
        for key, r in self._hits:
            if r.contains(QPointF(pos)):
                return key
        return None

    # -- interaction -------------------------------------------------------
    def popup(self, gpos):
        scr = QApplication.screenAt(gpos) or QApplication.primaryScreen()
        av = scr.availableGeometry()
        w, h = self.width(), self.height()
        x = gpos.x() - self._m - 4
        y = gpos.y() - self._m - 6
        if x + w > av.right() - 4:
            x = gpos.x() - w + self._m
        if y + h > av.bottom() - 6:
            y = av.bottom() - h - 6
        x = max(av.left() + 2, min(x, av.right() - w - 2))
        y = max(av.top() + 2, y)
        self.move(x, y)
        self.show()
        self.raise_()
        self.setWindowOpacity(0.0)
        anim = QPropertyAnimation(self, b'windowOpacity', self)
        anim.setDuration(130)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.start()
        self._anim = anim
        # 延后一点再挂，否则弹出那一帧的鼠标事件会立刻把自己关掉
        QTimer.singleShot(140, self._watch_outside)

    def _watch_outside(self):
        app = QApplication.instance()
        if app is not None and self.isVisible():
            app.installEventFilter(self)

    def _unwatch_outside(self):
        app = QApplication.instance()
        if app is not None:
            app.removeEventFilter(self)

    def closeEvent(self, e):
        self._unwatch_outside()
        super().closeEvent(e)

    def eventFilter(self, obj, ev):
        if ev.type() in (QEvent.MouseButtonPress, QEvent.MouseButtonDblClick):
            gp = None
            try:
                gp = ev.globalPos()
            except Exception:
                gp = None
            if gp is None:
                gp = QCursor.pos()
            if self.isVisible() and not self.frameGeometry().contains(gp):
                # 只关自己，不吞事件：底下那个窗口（面板的 ×、别的按钮）照常收到这一下
                self.close()
        elif ev.type() == QEvent.ApplicationDeactivate:
            self.close()
        return False

    def mouseMoveEvent(self, e):
        k = self._hit_at(e.pos())
        if k != self._hover:
            self._hover = k
            self.update()

    def leaveEvent(self, e):
        self._hover = None
        self.update()

    def mousePressEvent(self, e):
        self._down = self._hit_at(e.pos())

    def mouseReleaseEvent(self, e):
        k = self._hit_at(e.pos())
        was = self._down
        self._down = None
        if k and k == was:
            self.chosen.emit(k)
            self.close()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(e)

    # -- paint -------------------------------------------------------------
    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        r = QRectF(self._m, self._m, self._w, self._content_h)
        draw_liquid_shadow(p, r, 20, heavy=True)
        paint_glass(p, r, 20, photo=self._photo)

        for row in self._rows:
            kind = row[0]
            if kind == 'header':
                _k, rr, text, right = row
                p.setFont(font(10, QFont.Medium, 1.6))
                p.setPen(rgba(INK3, 236))
                p.drawText(rr, Qt.AlignLeft | Qt.AlignVCenter, text)
                if right:
                    p.setFont(font(10))
                    p.setPen(rgba(ACCENT, 200))
                    p.drawText(rr, Qt.AlignRight | Qt.AlignVCenter, right)
            elif kind == 'label':
                _k, rr, text = row
                p.setFont(self._label_font)
                p.setPen(rgba(INK2, 238))
                p.drawText(rr, Qt.AlignLeft | Qt.AlignVCenter, text)
            elif kind == 'chip':
                _k, cr, key, label, on = row
                hov = key == self._hover
                if on:
                    cg = QLinearGradient(cr.topLeft(), cr.bottomLeft())
                    cg.setColorAt(0.0, rgba('#A8CBF7', 168))
                    cg.setColorAt(1.0, rgba('#5E93DA', 128))
                    p.setPen(QPen(rgba('#DBEBFF', 180), 1.1))
                    p.setBrush(QBrush(cg))
                elif hov:
                    cg = QLinearGradient(cr.topLeft(), cr.bottomLeft())
                    cg.setColorAt(0.0, rgba('#FFFFFF', 74))
                    cg.setColorAt(1.0, rgba('#FFFFFF', 42))
                    p.setPen(QPen(rgba('#FFFFFF', 132), 1.0))
                    p.setBrush(QBrush(cg))
                else:
                    cg = QLinearGradient(cr.topLeft(), cr.bottomLeft())
                    cg.setColorAt(0.0, rgba('#FFFFFF', 40))
                    cg.setColorAt(1.0, rgba('#DCE9F8', 18))
                    p.setPen(QPen(rgba('#FFFFFF', 62), 1.0))
                    p.setBrush(QBrush(cg))
                p.drawRoundedRect(cr, 13.5, 13.5)
                p.setPen(QPen(rgba(WARM, 74 if on else 44), 1.0))
                p.drawLine(QPointF(cr.left() + 12, cr.top() + 1.2),
                           QPointF(cr.right() - 12, cr.top() + 1.2))
                p.setFont(font(12, QFont.Medium if on else QFont.Normal))
                p.setPen(rgba('#FFFFFF' if on else (INK if hov else INK2), 255))
                p.drawText(cr, Qt.AlignCenter, label)
            elif kind == 'item':
                _k, ir, key, label, checked, hint = row
                hov = key == self._hover
                if hov:
                    ig = QLinearGradient(ir.topLeft(), ir.bottomLeft())
                    ig.setColorAt(0.0, rgba('#FFFFFF', 44))
                    ig.setColorAt(1.0, rgba('#FFFFFF', 22))
                    p.setPen(Qt.NoPen)
                    p.setBrush(QBrush(ig))
                    p.drawRoundedRect(ir.adjusted(0, 1, 0, -1), 9, 9)
                    p.setPen(QPen(rgba(WARM, 52), 1.0))
                    p.drawLine(QPointF(ir.left() + 10, ir.top() + 2.2),
                               QPointF(ir.right() - 10, ir.top() + 2.2))
                if checked:
                    p.setPen(Qt.NoPen)
                    p.setBrush(rgba(ACCENT, 255))
                    p.drawEllipse(QPointF(ir.left() + 8, ir.center().y()), 2.6, 2.6)
                p.setFont(self._item_font)
                p.setPen(rgba(INK, 255))
                p.drawText(QRectF(ir.left() + 12, ir.top(), ir.width() - 40, ir.height()),
                           Qt.AlignLeft | Qt.AlignVCenter, label)
                if hint == '>':
                    pen = QPen(rgba(INK3, 205), 1.4)
                    pen.setCapStyle(Qt.RoundCap)
                    p.setPen(pen)
                    p.setBrush(Qt.NoBrush)
                    cx, cy = ir.right() - 12, ir.center().y()
                    p.drawLine(QPointF(cx - 1.6, cy - 4), QPointF(cx + 2.2, cy))
                    p.drawLine(QPointF(cx + 2.2, cy), QPointF(cx - 1.6, cy + 4))
                elif hint:
                    p.setFont(font(11))
                    p.setPen(rgba(INK3, 230))
                    p.drawText(ir.adjusted(0, 0, -10, 0),
                               Qt.AlignRight | Qt.AlignVCenter, hint)
            elif kind == 'sep':
                _k, sr = row
                hairline(p, sr.left() + 4, sr.right() - 4, sr.top())


class InputSheet(GlassWindow):
    """替代 QInputDialog：同样的玻璃卡，标题 / 说明 / 输入 / 两粒按钮。"""

    done = pyqtSignal()

    def __init__(self, title, prompt, default='', ok_text='确定'):
        super().__init__(title, '回车确认 · Esc 取消', ontop=True, width=380)
        self.value = None
        lab = QLabel(prompt)
        lab.setWordWrap(True)
        lab.setFont(font(12))
        lab.setStyleSheet('color:%s;background:transparent;' % INK2)
        self.body.addWidget(lab)
        self.field = Field(h=36, radius=11, px=13)
        self.field.setText(default)
        self.body.addWidget(self.field)
        row = QHBoxLayout()
        row.setContentsMargins(0, 4, 0, 0)
        row.setSpacing(8)
        row.addStretch(1)
        cancel = Button('取消', 'ghost', h=30, pad=14)
        ok = Button(ok_text, 'primary', h=30, pad=18)
        cancel.clicked.connect(self.close)
        ok.clicked.connect(self._accept)
        row.addWidget(cancel)
        row.addWidget(ok)
        self.body.addLayout(row)
        self.field.returnPressed.connect(self._accept)
        self.setWindowModality(Qt.ApplicationModal)
        self.adjustSize()
        self.setFixedHeight(self.sizeHint().height())

    def show_center(self):
        g = QApplication.primaryScreen().availableGeometry()
        self.move(g.center().x() - self.width() // 2,
                  g.center().y() - self.height() // 2)
        self.show()
        self.raise_()
        self.activateWindow()
        QTimer.singleShot(30, self._focus)

    def _focus(self):
        self.field.setFocus()
        self.field.selectAll()

    def _accept(self):
        self.value = self.field.text().strip()
        self.done.emit()
        self.close()

    def closeEvent(self, e):
        self.done.emit()
        super().closeEvent(e)


def ask_text(title, prompt, default=''):
    """同步版的输入请求；返回 None 表示用户取消。"""
    sheet = InputSheet(title, prompt, default)
    loop = QEventLoop()
    sheet.done.connect(loop.quit)
    sheet.show_center()
    loop.exec_()
    sheet.hide()
    return sheet.value


class ConfirmSheet(GlassWindow):
    """删除这类不可撤销的操作先问一句：同样是一张玻璃卡，不用原生 QMessageBox。"""

    done = pyqtSignal()

    def __init__(self, title, prompt, ok_text='删除', cancel_text='取消', danger=True):
        super().__init__(title, '这一步不能撤销', ontop=True, width=380)
        self.value = False
        lab = QLabel(prompt)
        lab.setWordWrap(True)
        lab.setFont(font(12))
        lab.setStyleSheet('color:%s;background:transparent;' % INK2)
        self.body.addWidget(lab)
        row = QHBoxLayout()
        row.setContentsMargins(0, 6, 0, 0)
        row.setSpacing(8)
        row.addStretch(1)
        cancel = Button(cancel_text, 'ghost', h=30, pad=14)
        ok = Button(ok_text, 'danger' if danger else 'primary', h=30, pad=18)
        cancel.clicked.connect(self.close)
        ok.clicked.connect(self._accept)
        row.addWidget(cancel)
        row.addWidget(ok)
        self.body.addLayout(row)
        self.setWindowModality(Qt.ApplicationModal)
        self.adjustSize()
        self.setFixedHeight(self.sizeHint().height())

    def show_center(self):
        g = QApplication.primaryScreen().availableGeometry()
        self.move(g.center().x() - self.width() // 2,
                  g.center().y() - self.height() // 2)
        self.show()
        self.raise_()
        self.activateWindow()

    def _accept(self):
        self.value = True
        self.done.emit()
        self.close()


def ask_confirm(title, prompt, ok_text='删除', cancel_text='取消', danger=True):
    """同步版确认框；用户点取消或按 Esc 都返回 False。"""
    sheet = ConfirmSheet(title, prompt, ok_text, cancel_text, danger)
    loop = QEventLoop()
    sheet.done.connect(loop.quit)
    sheet.show_center()
    loop.exec_()
    sheet.hide()
    return bool(sheet.value)


# ----------------------------------------------------------------- toast ----
def _ellipsize(s, f, width):
    fm = QFontMetrics(f)
    if fm.horizontalAdvance(s) <= width:
        return s
    while s and fm.horizontalAdvance(s + '…') > width:
        s = s[:-1]
    return s + '…'


def wrap_text(s, f, width, max_lines=2):
    """按像素宽度折行，最多 max_lines 行，放不下的收进省略号。"""
    fm = QFontMetrics(f)
    s = (s or '').replace('\r', ' ').replace('\n', ' ')
    lines, i, n = [], 0, len(s)
    while i < n and len(lines) < max_lines:
        j, fit = i, i
        while j < n and fm.horizontalAdvance(s[i:j + 1]) <= width:
            j += 1
            fit = j
        if fit == i:
            fit = i + 1
        lines.append(s[i:fit])
        i = fit
    if i < n and lines:
        lines[-1] = _ellipsize(lines[-1] + s[i:], f, width)
    return lines


class Toast(QWidget):
    """托盘通知的替代品：右下角一小片玻璃条，淡入 → 停留 → 淡出。

    完全自绘，和面板同一套雾蓝玻璃与暖白文字，不再调用系统通知气泡；
    桌宠收进托盘时也照样能看见。点一下立即收起，鼠标悬停时暂停计时。
    """

    M = 30                      # 投影留白
    W = 292                     # 卡片宽
    GAP = 12                    # 相邻两张卡片之间
    PAD = 14
    AV = 44                     # 头像直径
    MAX_LIVE = 3
    _live = []

    def __init__(self, title, text, avatar=None, secs=5.0):
        super().__init__(None)
        self._title = title or ''
        self._text = text or ''
        self._avatar = avatar
        self._total = max(1.0, float(secs))
        self._left = self._total
        self._paused = False
        self._closing = False
        self._anim = None
        self._f = font(12)
        self._ft = font(12, QFont.DemiBold)
        # 卡片高度跟着文字行数走：一行更薄，两行刚好放下
        # 右边那 44px 留给背景图里的小小身影
        tw = self.W - self.PAD * 2 - 44
        if avatar is not None:
            tw -= self.AV + 12
        self._lines = wrap_text(self._text, self._f, tw, 2)
        self._ch = 74 if len(self._lines) <= 1 else 90
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint |
                            Qt.WindowStaysOnTopHint |
                            Qt.WindowDoesNotAcceptFocus |
                            Qt.NoDropShadowWindowHint)
        self.setFixedSize(self.W + self.M * 2, self._ch + self.M * 2)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)
        self._tick = QTimer(self)
        self._tick.setInterval(40)
        self._tick.timeout.connect(self._step)

    # -- 生命周期 ----------------------------------------------------------
    def popup(self):
        Toast._live.append(self)
        while len(Toast._live) > Toast.MAX_LIVE:
            oldest = Toast._live[0]
            Toast._live.pop(0)
            try:
                oldest._fade_out(0)
            except Exception:
                pass
        Toast._reflow_all()
        self.setWindowOpacity(0.0)
        self.show()
        self.raise_()
        self._fade_to(1.0, 220, QEasingCurve.OutCubic)
        self._tick.start()
        return self

    def _step(self):
        if self._paused or self._closing:
            return
        self._left -= 0.04
        if self._left <= 0:
            self._left = 0.0
            self._tick.stop()
            self._fade_out(240)
        self.update()

    def _fade_to(self, end, ms, curve):
        a = QPropertyAnimation(self, b'windowOpacity', self)
        a.setDuration(int(ms))
        a.setStartValue(self.windowOpacity())
        a.setEndValue(float(end))
        a.setEasingCurve(curve)
        self._anim = a
        a.start()

    def _fade_out(self, ms=240):
        if self._closing:
            return
        self._closing = True
        self._tick.stop()
        if ms <= 0:
            self.close()
            return
        a = QPropertyAnimation(self, b'windowOpacity', self)
        a.setDuration(int(ms))
        a.setStartValue(self.windowOpacity())
        a.setEndValue(0.0)
        a.setEasingCurve(QEasingCurve.InCubic)
        a.finished.connect(self.close)
        self._anim = a
        a.start()

    def closeEvent(self, e):
        if self in Toast._live:
            Toast._live.remove(self)
        Toast._reflow_all()
        super().closeEvent(e)

    @classmethod
    def _reflow_all(cls):
        """最新的贴在右下角，旧的往上顶；间距按卡片本身算，不受投影留白影响。"""
        if not cls._live:
            return
        g = QApplication.primaryScreen().availableGeometry()
        bottom = g.bottom() - 18
        for t in reversed(cls._live):
            ch = t.height() - cls.M * 2
            top = bottom - ch
            x = g.right() - 18 - (t.width() - cls.M)
            t.move(max(g.left(), x), max(g.top(), top - cls.M))
            bottom = top - cls.GAP

    # -- 交互 --------------------------------------------------------------
    def enterEvent(self, e):
        self._paused = True
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._paused = False
        super().leaveEvent(e)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._fade_out(180)
        super().mousePressEvent(e)

    # -- 绘制 --------------------------------------------------------------
    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        r = QRectF(self.rect()).adjusted(self.M, self.M, -self.M, -self.M)
        draw_liquid_shadow(p, r, 18, heavy=True)
        paint_glass(p, r, 18, photo='toast')

        # 左侧头像：圆形裁切 + 一圈暖白细边
        d = float(self.AV)
        cx, cy = r.left() + self.PAD + d / 2, r.center().y()
        has_av = self._avatar is not None and not self._avatar.isNull()
        if has_av:
            clip = QPainterPath()
            clip.addEllipse(QPointF(cx, cy), d / 2, d / 2)
            p.save()
            p.setClipPath(clip)
            # 先超采样放大再缩进圆里，整张脸都在圆内，边缘也更干净
            pm = self._avatar.scaled(int(d * 3), int(d * 3),
                                     Qt.KeepAspectRatioByExpanding,
                                     Qt.SmoothTransformation)
            p.drawPixmap(QRectF(cx - d / 2, cy - d / 2, d, d), pm,
                         QRectF(0, 0, pm.width(), pm.height()))
            p.restore()
            p.setPen(QPen(rgba(WARM, 108), 1.0))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(cx, cy), d / 2, d / 2)

        # 右边那条是背景图里的小小身影，文字让开它，别压在腿上
        x = r.left() + self.PAD + (d + 12 if has_av else 0)
        w = r.right() - self.PAD - x - 44
        if self._title:
            p.setFont(self._ft)
            p.setPen(rgba(INK, 255))
            p.drawText(QRectF(x, r.top() + 12, w, 17),
                       Qt.AlignLeft | Qt.AlignVCenter,
                       _ellipsize(self._title, self._ft, w))
        p.setFont(self._f)
        p.setPen(rgba(INK2, 252))
        ly = r.top() + 31
        for line in self._lines:
            p.drawText(QRectF(x, ly, w, 17), Qt.AlignLeft | Qt.AlignVCenter, line)
            ly += 16

        # 底部一根会自己缩短的细线，表示还要停留多久
        by = r.bottom() - 8.5
        pw = r.width() - self.PAD * 2
        p.setPen(Qt.NoPen)
        p.setBrush(rgba('#FFFFFF', 46))
        p.drawRoundedRect(QRectF(r.left() + self.PAD, by, pw, 2.4), 1.2, 1.2)
        k = max(0.0, min(1.0, self._left / self._total))
        if k > 0.002:
            p.setBrush(rgba(ACCENT, 210))
            p.drawRoundedRect(QRectF(r.left() + self.PAD, by, pw * k, 2.4), 1.2, 1.2)


def toast(title, text, avatar=None, secs=5.0):
    """弹一条右下角玻璃通知。"""
    return Toast(title, text, avatar, secs).popup()
