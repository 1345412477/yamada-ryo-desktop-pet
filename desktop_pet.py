# -*- coding: utf-8 -*-
"""
猫耳山田凉 · 陪伴型桌宠 v7
- 无边框透明置顶窗口，拖拽移动、单击说话、双击摸头、右键菜单、系统托盘
- 轻微呼吸缩放 + 微微动态摇曳（无漂浮、无手臂摆动）
- 猫耳与发丝：头顶局部轻摆 + 偶发抖耳，脸/身体/脚保持不动；亚像素预渲染帧表 + 60fps 重绘
- 自然眨眼：6 帧渐变序列（快闭慢睁），随机间隔
- 微表情：普通/困倦/脸红/惊讶/无语/生气/无聊/瞌睡/开心，低频随机平滑切换；气泡不主动出现
- 长按拖动：切换"被拎起来"姿势
- 拖到屏幕左右边缘：吸附成「从屏幕边缘探头」——人被屏沿裁掉半边，从屏后探出来，
  过一会儿会自己缩回去再探头；鼠标移到她身上，她会多探出一点，头上爆一串四角星光
- 拖到屏幕下边缘：吸附成「只露头 + 双手扒住任务栏」的趴边姿势
- 校服 / 女仆装 / 演出服三套服装（素材缺失的服装自动隐藏）；配置持久化
- 随机待机动作：坐下、抱贝斯弹奏（缺少对应素材时该动作自动禁用，不会报错）
- 眼睛跟随鼠标：瞳孔按光标方向实时偏移（Live2D 风格）
- 健康提醒：喝水 / 久坐站立 / 备忘录，可开关、调间隔、看剩余时间
- 定时提醒：可指定某天某时某分（也可设每天同一时刻），可写提醒内容，可以排多条
- 任务列表：备忘录里的待办和所有定时提醒合成一张清单，可以勾掉（不再提醒）或删除
- 提醒送达方式可选：台词气泡 + 玻璃通知条，或「弹出提醒卡」（可稍后提醒）
- 通知不走系统原生气泡：右下角自绘玻璃条，与面板同色同形，悬停暂停、点击收起
- 备忘录：独立便签窗口，自动保存到用户目录；手动"站起来"可固定站姿
- 界面全部自绘：玻璃菜单 / 玻璃面板，没有系统原生菜单、标题栏、下拉框与复选框
- 托盘菜单保持精简，所有提醒选项集中在「提醒设置」面板（开关 / 间隔 / 方式 / 计时）
"""
import os
import sys
import math
import random
import json
import time
import ctypes

import numpy as np

import ui_kit as ui
import action_fx
import pet_chat
import pet_llm
import pet_voice
from task_store import TaskStore

from PyQt5.QtCore import (Qt, QTimer, QPoint, QPointF, QRect, QRectF, QThread,
                          QEvent, pyqtSignal)
from PyQt5.QtGui import (QPainter, QPixmap, QImage, QFont, QColor, QPainterPath,
                         QIcon, QBrush, QPen, QFontMetrics, QTransform,
                         QCursor, QLinearGradient)
from PyQt5.QtWidgets import (QApplication, QWidget, QSystemTrayIcon,
                             QVBoxLayout, QHBoxLayout, QGridLayout,
                             QScrollArea, QLabel, QFileDialog, QLineEdit)
from PyQt5.QtCore import QProcess


def res_path(name):
    if hasattr(sys, '_MEIPASS'):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, 'pet_assets', name)


CONFIG = os.path.join(os.path.expanduser('~'), '.yamada_pet_config.json')
# 界面字体：苹果上没有雅黑，用系统自带的苹方；Windows 继续雅黑。
UI_FONT = 'PingFang SC' if sys.platform == 'darwin' else 'Microsoft YaHei'
# 角色大小按百分比调，当前这版尺寸就是 50%，100% = 两倍大。
# SCALE 在模块加载时就要定下来（WIN_W/CHAR_W 都由它派生，全程序 50 多处引用），
# 所以设置里改完存盘后直接重启进程，切档才干净。
SCALE_BASE = 0.1833
SIZE_PCT_MIN, SIZE_PCT_MAX, SIZE_PCT_STEP, SIZE_PCT_DEFAULT = 30, 100, 5, 50


def _cfg_value(key, default):
    """只读一个键：常量区里要用，配置还没加载，单独开一次文件。"""
    try:
        with open(CONFIG, 'r', encoding='utf-8') as f:
            return json.load(f).get(key, default)
    except Exception:
        return default


def _start_pct():
    try:
        v = float(_cfg_value('size_pct', SIZE_PCT_DEFAULT))
    except (TypeError, ValueError):
        v = SIZE_PCT_DEFAULT
    return max(SIZE_PCT_MIN, min(SIZE_PCT_MAX, v))


SCALE = SCALE_BASE * (_start_pct() / float(SIZE_PCT_DEFAULT))
CW, CH = 640, 960
CHAR_W, CHAR_H = int(CW * SCALE), int(CH * SCALE)      # ~117 x 176
WIN_W = 200                                           # scaled down from 300
CHAR_TOP = 88                                         # reserved bubble zone above head
WIN_H = CHAR_TOP + CHAR_H + 20      # headroom for the wider bass frames
BLINK_N = 6
BLINK_DELAY = [1, 1, 2, 1, 2, 2]
GRAB_HOLD_MS = 380                                    # long-press duration to trigger grab
DOCK_MARGIN = 48                                      # px from screen edge to snap
EDGE_WIN_MARGIN = 80                                  # 离窗口左右边"落位位置"这么近就吸上去
EDGE_WIN_VMARGIN = 96                                 # 离窗口上沿/下沿"落位位置"这么近就吸上去
EDGE_WIN_FS_PAD = 3                                   # 窗口几乎铺满可用桌面就算"全屏"
# Each outfit's peek sprite frames the character differently. Measure the crown and
# fist-bottom per sprite (ratios of 960) so BOTH crop to the identical "head + two fists"
# reveal — nothing below the hands is ever drawn.
PEEK_FIST_F = {'peek': 0.786, 'maid_peek': 0.638}     # fist bottom y / 960 (fallback)
PEEK_CUT_PAD_F = 0.002                                # tiny pad below fists for anti-aliasing
# Peek artwork draws the head ~10% larger than the standing artwork (543 vs 496 px),
# so shrink the reveal frame to make the docked head match the un-docked head exactly.
PEEK_HEAD_SCALE = {'peek': 0.913, 'maid_peek': 0.909}  # fallback (measure script overrides)

# ---- 屏幕边缘探头 -----------------------------------------------------------
# 贴左右边时不再画"双手扒住边框"那张趴边图，改成从屏外探出半个身子的立绘：
# 窗口贴着屏幕边，立绘被窗口边界裁掉一部分，于是"屏幕边缘"本身就变成了遮挡物。
# 探头幅度用 0..1 的滑出量控制：0 = 整张图退到屏后，1 = 正好贴着屏沿。
EDGE_PEEK_W = 88             # 探头立绘的默认宽度（px）
# 三套探头立绘的构图不一样：校服只裁到胸口、女仆装连裙摆、演出服手臂横伸到画边，
# 都按同一个宽度缩的话脑袋会一大一小。下面按实测给每套自己的宽度，目标是头一样大；
# 没列出来的服装退回 EDGE_PEEK_W。
EDGE_PEEK_SIZES = {'school': 83, 'maid': 108, 'stage': 95}
# 有些立绘本身不是"被画边切开的"，人离左边还有一截透明留白，贴到屏沿后会露出一条缝；
# 这里给每套一个额外的"往屏里推"的像素量，把那条缝吃掉（推出去的像素会被窗口裁掉，
# 正好形成被屏沿切开的轮廓）。没列出来的服装不推。
EDGE_PEEK_PULL = {'maid': 14}
EDGE_SPRING_TAU = 0.09       # 探出 / 缩回的缓动时间常数（秒）
EDGE_DUCK_GAP = (16.0, 30.0) # 空闲时隔多久缩回屏后一次（秒），别太勤
EDGE_DUCK_STAY = (0.30, 0.75)  # 缩回去躲在屏后待多久再探出来（秒）
EDGE_HOVER_SCALE = 1.055     # 悬停时再往观众这边探一点的缩放
EDGE_HOVER_TILT = 2.2        # 悬停时抬头倾角（度）
EDGE_HOVER_TAU = 0.13        # 悬停进出的缓动时间常数（秒）
TOPMOST_REASSERT_TICKS = 30                           # re-assert z-order ~1s while docked

# ---- outfits -----------------------------------------------------------------
# name -> sprite filename prefix. A new outfit only needs matching art dropped into
# pet_assets with the right prefix; everything else (menu, blink, peek, turn, bass)
# is discovered from the files on disk.
OUTFIT_PREFIX = {'school': '', 'maid': 'maid_', 'stage': 'stage_'}
OUTFIT_NAMES = {'school': '校服', 'maid': '女仆装', 'stage': '演出服'}

PLAY_BEAT_TICKS = 7                                   # 旧的换帧速度（已由下面的叠化取代）
TAU = math.pi * 2.0
# 两帧动作的叠化周期（秒）：0→1→0 一圈正好一拍。弹贝斯跟 BEAT=0.55s 对上，
# 手压到最深处的那一刻，正好是火花最亮的一刻。
PLAY_SWAP_SECS = {'play': 0.55}

# ---- proactive actions (tray menu -> 动作) ----------------------------------
# Each entry maps to pet_assets/<prefix>stand_<frame>.png. 'sit' is special: it
# swaps the whole pose instead of the body frame. An action whose artwork is
# missing for the current outfit is simply not offered, so a new outfit never
# breaks the menu.
ACTION_FRAMES = {    'play':  ('guitar_0', 'guitar_1'),
    'drink': ('drink',),
    'read':  ('read',),
    'music': ('music',),
    'game':  ('game',),
    'walk':  ('walk_0', 'walk_1'),
    'beg':   ('beg_0',),          # 只给"没钱了"用，不进菜单也不进随机
}
HARD_CUT_ACTIONS = set()        # 两帧差在"少了一块"上的动作：按拍子硬切，不叠化
ACTION_MENU = (('sit', '坐下'), ('walk', '行走'), ('play', '弹贝斯'),
               ('drink', '喝水'), ('read', '看书'),
               ('music', '听音乐'), ('game', '玩游戏'))
ACTION_SECONDS = {'sit': (9, 14), 'play': (10, 16), 'drink': (7, 11),
                  'read': (9, 14), 'music': (9, 14), 'game': (8, 12),
                  'beg': (8, 11)}
ACTION_LINES = {
    'sit': '……坐一会儿。',
    'walk': '……走两步。',
    'play': '要听吗？就一段。',
    'drink': '咕噜……有点渴了。',
    'read': '这一段，再读一遍。',
    'music': '这个 bass line 不错。',
    'game': '这把……一定能过。',
    'beg': '……那个，我饿了。',
}
# Every action is allowed to fire on its own while the pet idles. Bass practice
# stays the signature pose (it is the character's thing), reading / music / game
# / drink come up about as often, sitting stays rare because it changes the whole
# silhouette. One action is never followed by the same one again, and a rest gap
# keeps the pet from acting non-stop.
IDLE_ACTION_WEIGHTS = (('play', 22), ('walk', 18), ('read', 14), ('music', 14),
                       ('game', 13), ('drink', 14), ('sit', 7))
IDLE_ACTION_RATE = 0.030          # chance per 1 s tick -> a pose roughly every 33 s
IDLE_GAP_SECONDS = (18, 40)       # quiet standing time between two actions

# ---- Live2D 式动效 ---------------------------------------------------------
# 动作不再靠"换图"说话：立绘本身不动，叠上去的形变、点头、翻页、音符全部是
# 时间 t 的连续周期函数（见 action_fx.py），所以每一帧都接得上、可以无限循环。
# 进出场各有一段过渡：旧姿势留在原处淡出成残影，新姿势从残影里长出来；
# 包络在动作结束前 0.45 秒就开始回 0，人物先回到中性姿势，再淡回站立，
# 于是首帧和末帧是同一张图，既不会闪回也不会跳切。
ACTION_FADE_IN = 0.30          # 起手：旧姿势淡出成残影的时长
ACTION_SETTLE_SECS = 0.45      # 收手：形变在这段时间里收回中性姿势

# ---- walking ---------------------------------------------------------------
# A random idle can walk her to another spot on the desktop. Two hand-drawn
# contact poses (A = left foot forward, B = right foot forward) alternate once
# per step; both are drawn from scratch, so no frame is ever a mirror. The two
# poses sit on one ground line at the same body height, which keeps the loop
# from jumping. The weight of the landing is supplied by a small vertical dip
# (3 px, easing back over the first 55% of each beat) rather than by a third
# artwork frame -- earlier "down" poses always came back standing straight.
# The window is moved on the 60 fps paint clock from a float accumulator, so
# travel is smooth instead of stepping a whole pixel per logic tick. Steps are
# counted, not timed, so one walk covers a random distance.
WALK_STEP_PX = 23.0           # travel per step, screen px
WALK_STEP_SECS = 0.40         # one step = one beat = this long
WALK_BEAT_SECS = WALK_STEP_SECS
WALK_STEPS = (4, 11)          # random number of steps per walk
WALK_EDGE_PAD = 10            # never walk closer than this to a screen edge
WALK_SETTLE_SECS = 0.16       # stand still this long before the pose resets
WALK_SPEED = WALK_STEP_PX / WALK_STEP_SECS
# two-beat loop: contact A -> contact B -> contact A ...
WALK_SEQ = (0, 1)
WALK_DIP_PX = 3.0             # drop on touchdown, in screen px
WALK_DIP_RECOVER = 0.55       # fraction of the beat spent easing back up

# ---- cat ear tips only ------------------------------------------------------
# ONLY the very tips of the two cat ears move, and only a hair's width: the ear
# base, the bangs, the face, the body and the shadow are pixel-identical to the
# rest pose. Each sprite is scanned once to find its two ear-tip clusters, and a
# soft cone around every tip carries the displacement; everything outside that
# cone is copied straight from the source bitmap, so it cannot shimmer at all.
# A rare short flick makes the tips twitch like a real cat's. Grabbed / docked /
# playing / sitting frames keep their own animation untouched.
# The sway is NOT computed per frame: a small table of complete sprite frames is
# pre-rendered once (lazily) and the live paint loop is a single blit, which is
# what keeps it smooth at 60 fps instead of rebuilding strips every frame.
EAR_SWAY_AMP = 0.85           # max drift at the very tip, in sprite px (~1 screen px)
EAR_SWAY_SPEED = 0.72         # slow idle drift (rad per unit of animation phase)
EAR_TWITCH_AMP = 1.25         # extra flick during a twitch (peak ≈ 2.0 px)
EAR_TWITCH_SECS = 0.30        # duration of one flick
EAR_TWITCH_GAP = (8, 17)      # seconds between spontaneous ear flicks
EAR_FRAME_STEP = 0.08         # px of drift between two cached frames
EAR_FRAME_MAX = 2.2           # cached drift range, +/- px
EAR_FRAME_N = int(round(EAR_FRAME_MAX / EAR_FRAME_STEP))   # 27 -> 55 frames
EAR_ZONE_H = 0.135            # ear search band, as a fraction of sprite height
EAR_ZONE_REACH = 0.052        # how far below a tip the cone reaches (fraction)
SWAY_PAD = 16                 # transparent margin so the offset shadow + max drift fit
MOTION_FPS_MS = 16            # ~60 fps repaint while the standing pose is live

# ---- which way the body faces ----------------------------------------------
# The sprites are drawn leaning a little to the viewer's LEFT: the drink cup, the
# bass neck and the open book all sit on that side. A pet parked in the right half
# of the screen reads as "looking back at the middle", which is what we want; once
# she is dragged into the LEFT half she is mirrored so she keeps looking inward.
# The flip lives in the painter's transform, so the shadow, the pre-rendered ear
# frames and the gaze offset all turn with her in one piece.
FACE_HYST = 26.0              # px of slack around the midline, so it cannot flicker
FACE_TURN_SECS = 0.22         # a quick pivot instead of an instant snap
FACE_MIN_MIX = 0.13           # never squash the sprite to zero width mid-turn

# ---- "being lifted" physics ------------------------------------------------
GRAB_BASE_ANG = -7.0          # resting lean while held up by the scruff
GRAB_LIMIT = 14.0             # swing clamp (window is only 41px wider than the sprite)
GRAB_STIFF = 26.0             # spring stiffness (1/s^2)
GRAB_DAMP = 3.2               # damping
GRAB_KICK = -150.0            # angular velocity impulse the moment she is picked up

LINES = [
    "今天也要一个人练习贝斯……", "钱……能借我一点吗？", "别、别盯着我看。",
    "音乐才不会背叛我。", "咕噜咕噜……有点饿了。", "哼，这个旋律不错。",
    "……你也在啊。", "独奏，才是最自由的。", "要听我弹一段吗？",
    "放学后还有乐队练习。", "别把我当怪人哦。", "嗯？有事吗？",
    "（小声）今天也……陪着我吧。", "练习曲弹到第几小节了……",
    "学校……也就那样吧。", "午饭？……又忘了带钱。",
    "社团活动？我一个人练就够了。", "别跟太近，我要去琴房。",
    "书包里只有拨片和零钱。", "走廊上的人，好吵。",
]
PET_LINES = ["唔……别摸头！", "……其实不讨厌。", "喵。", "哼，随你便。", "喵呜……"]
MAID_LINES = [
    "……这身衣服，很不好意思。", "主人？别乱说哦。", "打扫……就交给我吧。",
    "女仆，是认真的。", "围裙的带子……系歪了吗？", "擦桌子比弹贝斯难多了。",
    "茶要温的，别太烫。", "这套衣服，是别人硬塞给我的。",
    "扫地的时候，脑子里全是低音线。", "……别一直看，会分心的。",
    "主人的吩咐，我只听一遍。", "灰尘……比观众还难对付。",
]
STAGE_LINES = [
    "……今天，是演出前的练习。", "舞台上的噪音，我听得见。", "别拍，专心听就好。",
    "这首歌，是写给自己的。", "灯光太亮了……有点刺眼。", "下一首，慢一点。",
    "贝斯的声音，要再低一点。", "台下的声音，我全都听得见。",
    "别拍我，拍舞台。", "……这首，只弹一次。",
    "手指有点僵，先热身。", "音响的回授音，讨厌。",
]

# micro-expressions: mostly neutral, low-frequency lively ones. Every outfit now ships
# the full set (normal / sleepy / surprised / speechless / angry / bored / drowsy /
# happy), so a missing frame can no longer skew the roll.
# 'blush' is deliberately NOT in this pool: blushing is a shy reaction reserved for
# interactions (head pat / being picked up), never randomised.
EXPR_WEIGHTS = [('normal', 46), ('sleepy', 8), ('surprised', 6),
                ('speechless', 6), ('angry', 8), ('bored', 9),
                ('star', 6), ('happy', 8)]

# 设置页里逐项调节用的名字表（顺序跟权重表一致，方便两列排好看）
EXPR_LABELS = {'normal': '平常', 'sleepy': '困倦', 'surprised': '惊讶',
               'speechless': '无语', 'angry': '生气', 'bored': '无聊',
               'star': '星星眼', 'happy': '开心'}
ACTION_LABELS = dict(ACTION_MENU)
MULT_MIN, MULT_MAX, MULT_STEP = 0.0, 3.0, 0.5

# ---- health reminders --------------------------------------------------------
MEMO_PATH = os.path.join(os.path.expanduser('~'), '.yamada_pet_memo.txt')
TASKS_PATH = os.path.join(os.path.expanduser('~'), '.yamada_pet_tasks.json')
WATER_MINUTES = (15, 30, 45, 60)
STAND_MINUTES = (30, 45, 60, 90)
MEMO_MINUTES = (15, 30, 60, 120)
REMINDER_MINUTES = {'water': WATER_MINUTES, 'stand': STAND_MINUTES,
                    'memo': MEMO_MINUTES}
REMINDER_KINDS = ('water', 'stand', 'memo')
REMINDER_NAMES = {'water': '喝水提醒', 'stand': '久坐站立提醒',
                  'memo': '备忘录提醒', 'timer': '定时提醒'}
REMINDER_TITLES = {'water': '该喝水啦', 'stand': '起来站一会儿',
                   'memo': '别忘了你的备忘录', 'timer': '时间到了'}
REMINDER_TIPS = {
    'water': '放下杯子之前，先喝一口吧。',
    'stand': '站起来走两步，腰和肩膀都会松一点。',
    'memo': '写下来的事情，值得再看一眼。',
    'timer': '你设的时间到了，先停一下手边的事吧。',
}
# Portrait shown on each popup card. Files are pet_assets/card_<action>_<outfit>.png
# (built by build_card_art.py), so the card always matches the outfit she is
# currently wearing: water -> drinking, stand -> stretching, memo/timer -> bass.
CARD_ART = {'water': 'card_water', 'stand': 'card_stand',
            'memo': 'card_guitar', 'timer': 'card_guitar'}
CARD_ART_FALLBACK = 'stand_normal.png'
CARD_ART_H = 150              # on-card height of the portrait, in px
REMINDER_DEFAULTS = {'water': (True, 45), 'stand': (True, 60),
                     'memo': (False, 30)}
WATER_LINES = [
    "……水。你也该喝点了吧。", "别光盯着屏幕，喝口水。",
    "喉咙干了，练习会走音的。", "喝水时间。我也陪你歇一下。",
    "再不喝水，弦都要比我润了。", "……我可不想你练到脱水。",
]
STAND_LINES = [
    "坐太久了吧，起来站会儿。", "腰会僵的……站起来动动。",
    "一直坐着，灵感会生锈。", "休息一下，别把自己练坏了。",
    "站起来，走两步。我不看你。", "……起来吧，就一会儿。",
]
MEMO_LINES = [
    "……你记的东西，还留着呢。", "备忘录像拨片一样，别弄丢了。",
    "写下来的事，要去看一眼啊。", "我替你记着，但你也得读一读。",
]
REMINDER_LINES = {'water': WATER_LINES, 'stand': STAND_LINES, 'memo': MEMO_LINES}
STAND_HOLD_SECONDS = 90            # manual "stand up" pauses random idle actions
SNOOZE_MINUTES = 5                # "remind me later" from the popup
POPUP_AUTO_CLOSE = 90             # popup never blocks the desktop forever

DEFAULT_CFG = {"opacity": 100, "ontop": True,
               "outfit": "school", "x": None, "y": None,
               "water_on": True, "water_min": 45, "water_next": 0,
               "stand_on": True, "stand_min": 60, "stand_next": 0,
               "memo_on": False, "memo_min": 30, "memo_next": 0,
               "popup_on": True,   # optional timed popup dialog
               "size_pct": 50,     # 角色大小百分比，50 = 当前尺寸
               "act": {},          # 每个动作的随机权重倍率（0~3，缺省 1）
               "expr": {},         # 每个表情的随机权重倍率（0~3，缺省 1）
               "card_bg": None,    # 统一背景（wall/rain/night/bass），None = 各卡片各用各的
               "card_bg_img": None,  # 用户自己上传的背景图路径
               "llm": {"on": False, "base": "", "key": "", "model": "",
                       "timeout": 25, "persona": ""},
               "timers_migrated": False}
# 旧版本只能存一条定时提醒（下面这几个键）。第一次启动会把它搬进任务列表，
# 然后从配置里删掉，避免两处都存一份。
LEGACY_TIMER_KEYS = ('timer_on', 'timer_due', 'timer_label', 'timer_repeat')


class MemoWindow(ui.GlassWindow):
    """一块随手写的便签。存在用户目录，不放在 onefile 解包目录里，
    所以重打包、重启都不会丢。整窗自绘，没有系统标题栏。"""

    def __init__(self, ontop=True, on_remind=None, memo_on=False):
        super().__init__("备忘录", "自动保存到本机 · 刚刚写的不会丢",
                         ontop=ontop, width=400)
        self.on_remind = on_remind
        self.setWindowTitle("备忘录 · 山田凉")

        self.edit = ui.Note(px=13)
        self.edit.setPlaceholderText("例：\n· 下午三点交预算表\n· 记得买拨片\n· 周五排练")
        self.body.addWidget(self.edit, 1)

        foot = QHBoxLayout()
        foot.setContentsMargins(2, 2, 2, 0)
        foot.setSpacing(9)
        self.remind_toggle = ui.Toggle(bool(memo_on))
        self.remind_toggle.toggled.connect(self._toggle_remind)
        foot.addWidget(self.remind_toggle)
        cap = QLabel("定时提醒")
        cap.setFont(ui.font(12))
        cap.setStyleSheet('color:%s;background:transparent;' % ui.INK2)
        foot.addWidget(cap)
        foot.addStretch(1)
        self.status = QLabel("")
        self.status.setFont(ui.font(11))
        self.status.setStyleSheet('color:%s;background:transparent;' % ui.INK3)
        foot.addWidget(self.status)
        self.body.addLayout(foot)

        self.setFixedHeight(500)

        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(600)
        self._save_timer.timeout.connect(self.save)
        self.edit.textChanged.connect(self._on_change)
        try:
            with open(MEMO_PATH, 'r', encoding='utf-8') as f:
                self.edit.setPlainText(f.read())
        except Exception:
            pass
        self.status.setText("已载入" if os.path.exists(MEMO_PATH) else "空白备忘录")

    def set_remind_state(self, on):
        self.remind_toggle.set_on(bool(on), emit=False)
        if not self.status.text():
            self.status.setText("已开启提醒" if on else "未开启提醒")

    def set_text(self, text):
        """任务列表勾掉/删掉某一条之后，把编辑框里的内容同步成磁盘上的版本。"""
        self._save_timer.stop()
        self.edit.blockSignals(True)
        pos = self.edit.textCursor().position()
        self.edit.setPlainText(text)
        cur = self.edit.textCursor()
        cur.setPosition(min(pos, len(text)))
        self.edit.setTextCursor(cur)
        self.edit.blockSignals(False)
        self.status.setText("已同步任务列表 · " + time.strftime('%H:%M'))

    def _toggle_remind(self, on):
        state = self.on_remind() if self.on_remind else False
        self.remind_toggle.set_on(bool(state), emit=False)
        self.status.setText("已开启备忘录提醒" if state else "已关闭备忘录提醒")

    def _on_change(self):
        self.status.setText("输入中…")
        self._save_timer.start()

    def save(self):
        try:
            with open(MEMO_PATH, 'w', encoding='utf-8') as f:
                f.write(self.edit.toPlainText())
            self.status.setText("已保存 · " + time.strftime('%H:%M'))
        except Exception as e:
            self.status.setText("保存失败：%s" % e)

    def closeEvent(self, e):
        self._save_timer.stop()
        self.save()
        e.accept()


class ScheduleSheet(ui.GlassWindow):
    """指定「某天某时某分」的定时提醒，全自绘玻璃面板，不用任何原生日历控件。"""

    WEEK = '一二三四五六日'

    def __init__(self, pet):
        super().__init__("定时提醒", "选好某天某时某分 · 加进任务列表",
                         ontop=True, width=440)
        self.pet = pet
        self.setWindowTitle("定时提醒 · 山田凉")

        now = time.localtime()
        st = time.localtime(time.time() + 3600)

        # 日期：从今天起 90 天
        days = []
        base = time.mktime((now.tm_year, now.tm_mon, now.tm_mday,
                            0, 0, 0, 0, 0, -1))
        for i in range(90):
            t = time.localtime(base + i * 86400)
            label = "%d月%d日 周%s" % (t.tm_mon, t.tm_mday, self.WEEK[t.tm_wday])
            tag = {0: '今天', 1: '明天', 2: '后天'}.get(i)
            if tag:
                label += " · " + tag
            days.append((label, (t.tm_year, t.tm_mon, t.tm_mday)))

        sec1 = ui.Section("日期与时间")
        drow = QWidget()
        dh = QHBoxLayout(drow)
        dh.setContentsMargins(0, 0, 0, 0)
        dh.setSpacing(8)
        lab = QLabel("日期")
        lab.setFont(ui.font(12))
        lab.setStyleSheet('color:%s;background:transparent;' % ui.INK2)
        lab.setFixedWidth(34)
        dh.addWidget(lab)
        self.day_sel = ui.Select(days, w=216)
        i = self.day_sel.find_data((st.tm_year, st.tm_mon, st.tm_mday))
        if i >= 0:
            self.day_sel.set_index(i)
        dh.addWidget(self.day_sel)
        dh.addStretch(1)
        sec1.body.addWidget(drow)

        trow = QWidget()
        th = QHBoxLayout(trow)
        th.setContentsMargins(0, 0, 0, 0)
        th.setSpacing(8)
        lab2 = QLabel("时刻")
        lab2.setFont(ui.font(12))
        lab2.setStyleSheet('color:%s;background:transparent;' % ui.INK2)
        lab2.setFixedWidth(34)
        th.addWidget(lab2)
        self.hour_sel = ui.Select([("%02d 时" % h, h) for h in range(24)],
                                  w=104, index=st.tm_hour)
        self.min_sel = ui.Select([("%02d 分" % m, m) for m in range(60)],
                                 w=104, index=st.tm_min)
        th.addWidget(self.hour_sel)
        th.addWidget(self.min_sel)
        th.addStretch(1)
        sec1.body.addWidget(trow)
        self.body.addWidget(sec1)

        sec2 = ui.Section("提醒内容")
        self.text = ui.Field(h=34, radius=10, px=13)
        self.text.setPlaceholderText("到点想让她说什么？可以留空")
        sec2.body.addWidget(self.text)

        rrow = QWidget()
        rh = QHBoxLayout(rrow)
        rh.setContentsMargins(0, 2, 0, 0)
        rh.setSpacing(9)
        self.repeat = ui.Toggle(False)
        rh.addWidget(self.repeat)
        rlab = QLabel("每天同一时刻重复")
        rlab.setFont(ui.font(12))
        rlab.setStyleSheet('color:%s;background:transparent;' % ui.INK2)
        rh.addWidget(rlab)
        rh.addStretch(1)
        sec2.body.addWidget(rrow)
        self.body.addWidget(sec2)

        self.hint = QLabel("")
        self.hint.setFont(ui.font(11))
        self.hint.setStyleSheet('color:%s;background:transparent;' % ui.INK3)
        self.body.addWidget(self.hint)

        foot = QHBoxLayout()
        foot.setContentsMargins(0, 2, 0, 0)
        foot.setSpacing(8)
        prev = ui.Button("预览弹窗", "ghost", h=32, pad=13, px=12)
        prev.clicked.connect(self._preview)
        foot.addWidget(prev)
        foot.addStretch(1)
        cancel = ui.Button("取消", "ghost", h=32, pad=14, px=12)
        cancel.clicked.connect(self.close)
        foot.addWidget(cancel)
        ok = ui.Button("加入任务列表", "primary", h=32, pad=20, px=12)
        ok.clicked.connect(self._save)
        foot.addWidget(ok)
        self.body.addLayout(foot)
        self.adjustSize()

    def _preview(self):
        self.pet.preview_schedule(self.text.text().strip())

    def _save(self):
        y, mo, d = self.day_sel.current_data()
        hh, mm = self.hour_sel.current_data(), self.min_sel.current_data()
        label, repeat = self.text.text().strip(), self.repeat.is_on()
        self.pet.start_datetime(y, mo, d, hh, mm, label, repeat)
        self.close()

    def closeEvent(self, e):
        if getattr(self.pet, 'schedule', None) is self:
            self.pet.schedule = None
        super().closeEvent(e)


class LookPanel(ui.GlassWindow):
    """外观：背景、角色大小、每个动作和表情的随机频率。一屏，不翻页。"""

    def __init__(self, pet, ontop=True):
        super().__init__("外观设置", "点一下即时生效 · 大小要重启一下",
                         ontop=ontop, width=460)
        self.pet = pet
        self._loading = True
        self.setWindowTitle("外观设置 · 山田凉")
        self.mult_steps = {'act': {}, 'expr': {}}

        # -- 卡片背景 ------------------------------------------------------
        sec1 = ui.Section("卡片背景")
        row = QWidget()
        rh = QHBoxLayout(row)
        rh.setContentsMargins(0, 0, 0, 0)
        rh.setSpacing(8)
        self.thumbs = {}
        for key in ui.CARD_BG_ORDER:
            t = ui.Thumb(key, ui.CARD_BG_NAMES[key], ui.card_photo(key), w=82, h=56)
            t.clicked.connect(self._pick_bg)
            rh.addWidget(t)
            self.thumbs[key] = t
        rh.addStretch(1)
        sec1.body.addWidget(row)

        up = QWidget()
        uh = QHBoxLayout(up)
        uh.setContentsMargins(0, 2, 0, 0)
        uh.setSpacing(10)
        self.up_btn = ui.Button("从相册选一张", "ghost", h=28, pad=14, px=12)
        self.up_btn.clicked.connect(self._pick_file)
        uh.addWidget(self.up_btn)
        self.bg_state = QLabel("")
        self.bg_state.setFont(ui.font(11))
        self.bg_state.setStyleSheet('color:%s;background:transparent;' % ui.INK3)
        uh.addWidget(self.bg_state, 1)
        sec1.body.addWidget(up)
        self.body.addWidget(sec1)

        # -- 大小 ----------------------------------------------------------
        sec2 = ui.Section("角色大小")
        srow = QWidget()
        sh = QHBoxLayout(srow)
        sh.setContentsMargins(2, 0, 2, 0)
        sh.setSpacing(10)
        self.size_step = ui.Stepper(self.pet.cfg.get('size_pct', SIZE_PCT_DEFAULT),
                                    SIZE_PCT_MIN, SIZE_PCT_MAX, SIZE_PCT_STEP,
                                    w=104, h=26, fmt='{:.0f}%', px=12)
        self.size_step.changed.connect(self._pick_size)
        sh.addWidget(self.size_step)
        tip = QLabel("现在这版就是 50%，100% 是两倍大")
        tip.setFont(ui.font(11))
        tip.setStyleSheet('color:%s;background:transparent;' % ui.INK3)
        sh.addWidget(tip, 1)
        sec2.body.addWidget(srow)
        self.body.addWidget(sec2)

        # -- 动作 / 表情频率 ------------------------------------------------
        self.body.addWidget(self._mult_section(
            "动作频率", 'act', [nm for nm, _w in IDLE_ACTION_WEIGHTS],
            ACTION_LABELS, "0 = 不再自己动，3× = 明显偏多"))

        self.body.addWidget(self._mult_section(
            "表情频率", 'expr', [nm for nm, _w in EXPR_WEIGHTS],
            EXPR_LABELS, "平常调高会让她更少做表情"))

        # -- 底部 ----------------------------------------------------------
        foot = QHBoxLayout()
        foot.setContentsMargins(0, 2, 0, 0)
        self.apply_btn = ui.Button("重启生效", "primary", h=32, pad=18)
        self.apply_btn.clicked.connect(self.pet.restart_pet)
        self.apply_btn.setVisible(False)
        foot.addWidget(self.apply_btn)
        foot.addStretch(1)
        reset = ui.Button("恢复默认", "ghost", h=32, pad=16, px=12)
        reset.clicked.connect(self._reset)
        foot.addWidget(reset)
        done = ui.Button("完成", "ghost", h=32, pad=20)
        done.clicked.connect(self.close)
        foot.addWidget(done)
        self.body.addLayout(foot)

        self.adjustSize()
        self.setFixedHeight(self.sizeHint().height())
        self._loading = False
        self.refresh()

    # -- 两列网格：名字 + 倍率 -------------------------------------------
    def _mult_section(self, title, kind, ids, labels, tip):
        sec = ui.Section(title)
        box = QWidget()
        g = QGridLayout(box)
        g.setContentsMargins(2, 0, 2, 0)
        g.setHorizontalSpacing(12)
        g.setVerticalSpacing(1)
        for i, key in enumerate(ids):
            cell = QWidget()
            cell.setFixedHeight(22)
            h = QHBoxLayout(cell)
            h.setContentsMargins(0, 0, 0, 0)
            h.setSpacing(6)
            cap = QLabel(labels.get(key, key))
            cap.setFont(ui.font(11))
            cap.setStyleSheet('color:%s;background:transparent;' % ui.INK2)
            cap.setFixedWidth(44)
            h.addWidget(cap)
            cur = (self.pet.act_mult(key) if kind == 'act'
                   else self.pet.expr_mult(key))
            st = ui.Stepper(cur, MULT_MIN, MULT_MAX, MULT_STEP,
                            w=100, h=22, fmt='{:.1f}×', px=11)
            st.changed.connect(lambda v, k=key, kd=kind: self.pet.set_mult(kd, k, v))
            h.addWidget(st, 1)
            g.addWidget(cell, i // 2, i % 2)
            self.mult_steps[kind][key] = st
        sec.body.addWidget(box)
        note = QLabel(tip)
        note.setFont(ui.font(10))
        note.setStyleSheet('color:%s;background:transparent;' % ui.INK3)
        sec.body.addWidget(note)
        return sec

    # -- 状态 --------------------------------------------------------------
    def refresh(self):
        self._loading = True
        try:
            pick, custom = ui.current_card_bg()
            for k, t in self.thumbs.items():
                t.set_on(bool(pick) and not custom and k == pick)
            self.up_btn.setText("换一张" if custom else "从相册选一张")
            if custom:
                self.bg_state.setText("当前：我的图片")
            elif pick:
                self.bg_state.setText("当前：%s" % ui.CARD_BG_NAMES.get(pick, pick))
            else:
                self.bg_state.setText("当前：默认 · 各卡片各用各的")

            pct = int(self.pet.cfg.get('size_pct', SIZE_PCT_DEFAULT))
            self.size_step.set_value(pct)
            self.apply_btn.setVisible(pct != _running_pct())
            for kind, d in self.mult_steps.items():
                for k, st in d.items():
                    v = (self.pet.act_mult(k) if kind == 'act'
                         else self.pet.expr_mult(k))
                    st.set_value(v)
        finally:
            self._loading = False

    # -- 用户操作 ----------------------------------------------------------
    def _pick_bg(self, key):
        if self._loading:
            return
        pick, custom = ui.current_card_bg()
        if not custom and pick == key:
            return
        ui.set_card_bg(key, None)
        self.pet.cfg['card_bg'] = key
        self.pet.cfg['card_bg_img'] = None
        self.pet.save_cfg()
        self.refresh()
        self.pet.repaint()
        self.update()

    def _pick_file(self):
        path, _f = QFileDialog.getOpenFileName(
            self, "选一张图片作背景", os.path.expanduser('~'),
            "图片 (*.png *.jpg *.jpeg *.bmp *.webp)")
        if not path:
            return                      # 取消：什么都不改
        ui.set_card_bg(None, path)
        self.pet.cfg['card_bg'] = None
        self.pet.cfg['card_bg_img'] = path
        self.pet.save_cfg()
        self.refresh()
        self.pet.repaint()
        self.update()

    def _pick_size(self, pct):
        if self._loading:
            return
        pct = int(round(pct))
        self.pet.cfg['size_pct'] = pct
        self.pet.save_cfg()
        self.apply_btn.setVisible(pct != _running_pct())

    def _reset(self):
        """一键回到出厂：四张背景按卡片分配，大小 50%，所有倍率 1.0。"""
        self.pet.cfg['act'] = {}
        self.pet.cfg['expr'] = {}
        self.pet.cfg['size_pct'] = SIZE_PCT_DEFAULT
        ui.set_card_bg(None, None)
        self.pet.cfg['card_bg'] = None
        self.pet.cfg['card_bg_img'] = None
        self.pet.save_cfg()
        self.refresh()
        self.pet.repaint()
        self.update()

    def showEvent(self, e):
        self.refresh()
        super().showEvent(e)


class TestThread(QThread):
    """设置页里的「测一下」：发一句最短的话，别把界面卡住。"""

    done = pyqtSignal(bool, str)

    def __init__(self, cfg, parent=None):
        super().__init__(parent)
        self.cfg = dict(cfg or {})

    def run(self):
        try:
            ok, msg = pet_llm.self_test(self.cfg)
        except Exception as e:
            ok, msg = False, str(e)[:60]
        self.done.emit(ok, msg)


class ModelPanel(ui.GlassWindow):
    """对话模型。办事（提醒 / 待办 / 整理桌面）永远走本地规则，这里只接管闲聊。"""

    def __init__(self, pet, ontop=True):
        super().__init__("对话模型", "只接管闲聊 · 提醒和待办还是本地的",
                         ontop=ontop, width=436)
        self.pet = pet
        self.cfg = dict(pet.cfg.get('llm') or {})
        self.setWindowTitle("对话模型 · 山田凉")
        self._loading = True

        # -- 开关 ----------------------------------------------------------
        sec1 = ui.Section("开关")
        row = QWidget()
        h = QHBoxLayout(row)
        h.setContentsMargins(2, 0, 2, 0)
        h.setSpacing(9)
        self.toggle = ui.Toggle(bool(self.cfg.get('on')))
        self.toggle.toggled.connect(self._toggle)
        h.addWidget(self.toggle)
        cap = QLabel("让她用模型聊天")
        cap.setFont(ui.font(12))
        cap.setStyleSheet('color:%s;background:transparent;' % ui.INK2)
        h.addWidget(cap)
        h.addStretch(1)
        sec1.body.addWidget(row)
        self.body.addWidget(sec1)

        # -- 先挑一家 -------------------------------------------------------
        sec2 = ui.Section("先挑一家")
        prow = QWidget()
        ph = QHBoxLayout(prow)
        ph.setContentsMargins(2, 0, 2, 0)
        ph.setSpacing(6)
        for key, name, _b, _m in pet_llm.PRESETS:
            b = ui.Button(name, "ghost", h=26, pad=11, px=11)
            b.clicked.connect(lambda _c=False, k=key: self._preset(k))
            ph.addWidget(b)
        ph.addStretch(1)
        sec2.body.addWidget(prow)
        note = QLabel("点了会填好地址和模型名，密钥还是要自己粘")
        note.setFont(ui.font(10))
        note.setStyleSheet('color:%s;background:transparent;' % ui.INK3)
        sec2.body.addWidget(note)
        self.body.addWidget(sec2)

        # -- 接口 ----------------------------------------------------------
        sec3 = ui.Section("接口")
        self.base = ui.Field(px=12, h=30)
        self.base.setPlaceholderText("https://api.deepseek.com/v1")
        self.model = ui.Field(px=12, h=30)
        self.model.setPlaceholderText("deepseek-chat")
        self.key = ui.Field(px=12, h=30)
        self.key.setEchoMode(QLineEdit.Password)
        self.key.setPlaceholderText("sk-…… 本地 Ollama 不用填")
        for lb, w in (("地址", self.base), ("模型", self.model), ("密钥", self.key)):
            sec3.body.addWidget(self._row(lb, w))
            w.editingFinished.connect(self._save)
        self.body.addWidget(sec3)

        # -- 性格 ----------------------------------------------------------
        sec4 = ui.Section("性格")
        self.persona = ui.Note(px=12)
        self.persona.setFixedHeight(76)
        self.persona.setPlaceholderText(
            "留空就是原设定。想调就写在这儿，例如：说话再懒一点，"
            "别老提贝斯，偶尔毒舌但别刻薄")
        self.persona.textChanged.connect(self._persona_changed)
        sec4.body.addWidget(self.persona)
        tip = QLabel("底子是山田凉（孤独摇滚）：短句、冷淡、别扭，1~2 句 45 字内。"
                     "这里写的会作为补充设定，跟原设定冲突时以你写的为准。")
        tip.setWordWrap(True)
        tip.setFont(ui.font(10))
        tip.setStyleSheet('color:%s;background:transparent;' % ui.INK3)
        sec4.body.addWidget(tip)
        self.body.addWidget(sec4)

        # -- 记忆 ----------------------------------------------------------
        sec5 = ui.Section("记忆")
        mrow = QWidget()
        mh = QHBoxLayout(mrow)
        mh.setContentsMargins(2, 0, 2, 0)
        mh.setSpacing(9)
        self.mem_lb = QLabel("")
        self.mem_lb.setFont(ui.font(11))
        self.mem_lb.setStyleSheet('color:%s;background:transparent;' % ui.INK2)
        mh.addWidget(self.mem_lb, 1)
        self.mem_clr = ui.Button("清空", "ghost", h=26, pad=11, px=11)
        self.mem_clr.clicked.connect(self._clear_mem)
        mh.addWidget(self.mem_clr)
        sec5.body.addWidget(mrow)
        mtip = QLabel("你说的名字、工作、喜好会自动记下来，重启也还在；"
                      "聊天里问「你记得我什么」能查。存储在本机 ~/.yamada_pet_memory.json。")
        mtip.setWordWrap(True)
        mtip.setFont(ui.font(10))
        mtip.setStyleSheet('color:%s;background:transparent;' % ui.INK3)
        sec5.body.addWidget(mtip)
        self.body.addWidget(sec5)

        # -- 底部 ----------------------------------------------------------
        foot = QWidget()
        fh = QHBoxLayout(foot)
        fh.setContentsMargins(0, 2, 0, 0)
        fh.setSpacing(10)
        self.test_btn = ui.Button("测一下", "ghost", h=32, pad=14, px=12)
        self.test_btn.clicked.connect(self._test)
        fh.addWidget(self.test_btn)
        self.state = QLabel("")
        self.state.setFont(ui.font(11))
        self.state.setStyleSheet('color:%s;background:transparent;' % ui.INK3)
        fh.addWidget(self.state, 1)
        done = ui.Button("完成", "ghost", h=32, pad=20)
        done.clicked.connect(self.close)
        fh.addWidget(done)
        self.body.addWidget(foot)

        self.adjustSize()
        self.setFixedHeight(self.sizeHint().height())
        self._loading = False
        self.refresh()

    def _row(self, cap, w):
        box = QWidget()
        h = QHBoxLayout(box)
        h.setContentsMargins(2, 1, 2, 1)
        h.setSpacing(9)
        lb = QLabel(cap)
        lb.setFont(ui.font(11))
        lb.setFixedWidth(30)
        lb.setStyleSheet('color:%s;background:transparent;' % ui.INK2)
        h.addWidget(lb)
        h.addWidget(w, 1)
        return box

    def refresh(self):
        self._loading = True
        self.toggle.set_on(bool(self.cfg.get('on')))
        self.base.setText(self.cfg.get('base') or '')
        self.model.setText(self.cfg.get('model') or '')
        self.key.setText(self.cfg.get('key') or '')
        self.persona.setPlainText(self.cfg.get('persona') or '')
        if pet_llm.enabled(self.cfg):
            self.state.setText("已开启")
        elif self.cfg.get('on'):
            self.state.setText("还差地址")
        else:
            self.state.setText("没开 · 只回固定话术")
        self._loading = False
        self._refresh_mem()

    def _mem_obj(self):
        return getattr(getattr(self.pet, 'chat', None), 'mem', None)

    def _refresh_mem(self):
        mem = self._mem_obj()
        if mem is None:
            self.mem_lb.setText("这一版没带记忆模块")
            return
        st = mem.stats()
        if not st['facts'] and not st['notes'] and not st['hist']:
            self.mem_lb.setText("还什么都没记")
        else:
            self.mem_lb.setText("记住 %d 件事 · %d 条叮嘱 · 最近 %d 句" % (
                st['facts'], st['notes'], st['hist']))
        self.mem_clr.setText("清空")

    def _clear_mem(self):
        mem = self._mem_obj()
        if mem is None:
            return
        mem.forget_all()
        chat = getattr(self.pet, 'chat', None)
        if chat is not None:
            try:
                chat.history = []        # 内存里那几轮也一起扔了，不然她还记得
            except Exception:
                pass
        self._refresh_mem()
        self.mem_clr.setText("已清空")

    def _save(self):
        if self._loading:
            return
        self.cfg['base'] = self.base.text().strip()
        self.cfg['model'] = self.model.text().strip()
        self.cfg['key'] = self.key.text().strip()
        box = getattr(self, 'persona', None)
        if box is not None:
            self.cfg['persona'] = box.toPlainText().strip()
        self.pet.cfg['llm'] = dict(self.cfg)
        self.pet.save_cfg()

    def _persona_changed(self):
        """性格是多行输入，边打边存太吵，停手 0.7 秒再落盘。"""
        if self._loading:
            return
        QTimer.singleShot(700, self._save_persona)

    def _save_persona(self):
        if self._loading:
            return
        txt = self.persona.toPlainText().strip()
        if txt == (self.cfg.get('persona') or ''):
            return
        self.cfg['persona'] = txt
        self.pet.cfg['llm'] = dict(self.cfg)
        self.pet.save_cfg()

    def _toggle(self, on):
        if self._loading:
            return
        self.cfg['on'] = bool(on)
        self._save()
        self.state.setText("已开启" if pet_llm.enabled(self.cfg)
                           else ("还差地址" if on else "没开 · 只回固定话术"))

    def _preset(self, key):
        for k, _name, base, model in pet_llm.PRESETS:
            if k != key:
                continue
            self.base.setText(base)
            if model:
                self.model.setText(model)
            self.model.setPlaceholderText(
                "推理接入点 ID，ep- 开头" if k == 'doubao' else "deepseek-chat")
            self._save()
            self.state.setText("已填好地址 · 粘上密钥再测一下")
            return

    def _test(self):
        self._save()
        if not (self.cfg.get('base') and self.cfg.get('model')):
            self.state.setText("地址和模型名要先填上")
            return
        self.test_btn.setEnabled(False)
        self.state.setText("正在问……")
        th = TestThread(self.cfg, self)
        self._test_th = th
        th.done.connect(self._tested)
        th.start()

    def _tested(self, ok, msg):
        self.test_btn.setEnabled(True)
        self.state.setText(msg)
        self.state.setStyleSheet(
            'color:%s;background:transparent;' % (ui.ACCENT if ok else '#F0A9A2'))

    def showEvent(self, e):
        self.refresh()
        self.state.setStyleSheet('color:%s;background:transparent;' % ui.INK3)
        super().showEvent(e)


def _running_pct():
    """当前进程跑的是百分之多少（跟配置里存的可能不一样）。"""
    return int(round(SCALE / SCALE_BASE * SIZE_PCT_DEFAULT))


class ReminderSettings(ui.GlassWindow):
    """所有提醒选项都收在这一张卡里：开关、间隔、送达方式、计时。
    改动即时生效，不嵌套子面板。"""

    def __init__(self, pet, ontop=True):
        super().__init__("提醒设置", "改动即时生效 · 关掉这张卡也不会丢",
                         ontop=ontop, width=560)
        self.pet = pet
        self._loading = False
        self.setWindowTitle("提醒设置 · 山田凉")

        # -- 周期提醒 ------------------------------------------------------
        sec1 = ui.Section("周期提醒")
        self.rows = {}
        for kind in REMINDER_KINDS:
            row = QWidget()
            row.setFixedHeight(30)
            h = QHBoxLayout(row)
            h.setContentsMargins(2, 0, 2, 0)
            h.setSpacing(10)
            tg = ui.Toggle()
            tg.toggled.connect(lambda on, k=kind: self._on_toggle(k, on))
            h.addWidget(tg)
            name = QLabel(REMINDER_NAMES[kind])
            name.setFont(ui.font(13))
            name.setStyleSheet('color:%s;background:transparent;' % ui.INK)
            name.setFixedWidth(66)
            h.addWidget(name)
            sel = ui.Select([("每 %d 分钟" % v, v) for v in REMINDER_MINUTES[kind]], w=104)
            sel.changed.connect(lambda _v, k=kind: self._on_interval(k))
            h.addWidget(sel)
            left = QLabel("")
            left.setFont(ui.font(11))
            left.setStyleSheet('color:%s;background:transparent;' % ui.INK3)
            h.addWidget(left, 1)
            test = ui.Button("测试", "ghost", h=26, pad=10, px=11)
            test.clicked.connect(lambda _=False, k=kind: self.pet.test_reminder(k))
            h.addWidget(test)
            sec1.body.addWidget(row)
            self.rows[kind] = (tg, sel, left)
        self.body.addWidget(sec1)

        # -- 提醒方式 ------------------------------------------------------
        sec2 = ui.Section("提醒方式")
        self.rb_quiet = ui.RadioRow("安静模式", "只在桌宠旁冒一句话，并通知托盘")
        self.rb_card = ui.RadioRow("卡片提醒", "弹出一张提醒卡，可以「稍后提醒」")
        self.rb_quiet.clicked.connect(lambda: self._pick_mode('quiet'))
        self.rb_card.clicked.connect(lambda: self._pick_mode('card'))
        quietrow = QWidget()
        qh = QHBoxLayout(quietrow)
        qh.setContentsMargins(0, 0, 0, 0)
        qh.setSpacing(8)
        qh.addWidget(self.rb_quiet, 1)
        qprev = ui.Button("预览气泡", "ghost", h=26, pad=10, px=11)
        qprev.clicked.connect(self.pet.preview_bubble)
        qh.addWidget(qprev, 0, Qt.AlignTop)
        sec2.body.addWidget(quietrow)
        cardrow = QWidget()
        ch = QHBoxLayout(cardrow)
        ch.setContentsMargins(0, 0, 0, 0)
        ch.setSpacing(8)
        ch.addWidget(self.rb_card, 1)
        prev = ui.Button("预览卡片", "ghost", h=26, pad=10, px=11)
        prev.clicked.connect(self.pet.preview_popup)
        ch.addWidget(prev, 0, Qt.AlignTop)
        sec2.body.addWidget(cardrow)
        self.body.addWidget(sec2)

        # -- 定时提醒 ------------------------------------------------------
        sec3 = ui.Section("定时提醒 · 列表")
        at = QWidget()
        ah = QHBoxLayout(at)
        ah.setContentsMargins(0, 0, 0, 0)
        ah.setSpacing(8)
        cap = QLabel("新增")
        cap.setFont(ui.font(11))
        cap.setStyleSheet('color:%s;background:transparent;' % ui.INK3)
        cap.setFixedWidth(44)
        ah.addWidget(cap)
        setbtn = ui.Button("提醒设置", "ghost", h=30, pad=14, px=12)
        setbtn.clicked.connect(self.pet.open_schedule)
        ah.addWidget(setbtn)
        listbtn = ui.Button("任务列表", "ghost", h=30, pad=12, px=12)
        listbtn.clicked.connect(self.pet.open_tasklist)
        ah.addWidget(listbtn)
        sprev = ui.Button("预览弹窗", "ghost", h=30, pad=12, px=12)
        sprev.clicked.connect(self.pet.preview_schedule)
        ah.addWidget(sprev)
        ah.addStretch(1)
        sec3.body.addWidget(at)

        state = QWidget()
        sh = QHBoxLayout(state)
        sh.setContentsMargins(0, 0, 0, 0)
        sh.setSpacing(8)
        sh.addSpacing(52)
        self.timer_state = QLabel("")
        self.timer_state.setFont(ui.font(11))
        self.timer_state.setStyleSheet('color:%s;background:transparent;' % ui.INK2)
        self.timer_state.setWordWrap(True)
        sh.addWidget(self.timer_state, 1)
        sec3.body.addWidget(state)
        self.body.addWidget(sec3)

        foot = QHBoxLayout()
        foot.setContentsMargins(0, 2, 0, 0)
        foot.addStretch(1)
        done = ui.Button("完成", "primary", h=32, pad=20)
        done.clicked.connect(self.close)
        foot.addWidget(done)
        self.body.addLayout(foot)

        self.adjustSize()
        self.setFixedHeight(self.sizeHint().height())

        self._tick = QTimer(self)
        self._tick.timeout.connect(self._refresh_labels)
        self._tick.start(1000)
        self.refresh()

    # -- state <-> widgets -------------------------------------------------
    def refresh(self):
        self._loading = True
        try:
            for kind, (tg, combo, _left) in self.rows.items():
                tg.set_on(bool(self.pet.cfg.get(kind + '_on')), emit=False)
                i = combo.find_data(int(self.pet.cfg.get(kind + '_min')))
                if i >= 0:
                    combo.set_index(i, emit=False)
            card = bool(self.pet.cfg.get('popup_on'))
            self.rb_card.set_checked(card)
            self.rb_quiet.set_checked(not card)
        finally:
            self._loading = False
        self._refresh_labels()

    def _refresh_labels(self):
        cfg = self.pet.cfg
        for kind, (tg, _combo, left) in self.rows.items():
            if tg.is_on():
                nxt = float(cfg.get(kind + '_next', 0) or 0)
                left.setText("剩 " + self.pet._fmt_left(nxt - time.time()))
            else:
                left.setText("已关闭")
        timers = self.pet.tasks.pending_timers()
        memo_n = len(self.pet.tasks.memo_pending())
        if not timers:
            self.timer_state.setText("当前：没有定时提醒 · 备忘录待办 %d 项" % memo_n)
            return
        nxt = timers[0]
        label = (nxt['text'] or '时间到了').strip()
        if len(label) > 16:
            label = label[:15] + '…'
        when = time.strftime('%m月%d日 %H:%M', time.localtime(nxt['due']))
        left = self.pet._fmt_dur(nxt['due'] - time.time())
        self.timer_state.setText("当前：%d 条定时提醒 · 下一个 %s · 剩 %s · %s%s"
                                 % (len(timers), when, left, label,
                                    " · 每天" if nxt['repeat'] else ""))

    # -- user edits --------------------------------------------------------
    def _on_toggle(self, kind, on):
        if self._loading:
            return
        if bool(self.pet.cfg.get(kind + '_on')) != bool(on):
            self.pet.toggle_reminder(kind)
        self._refresh_labels()

    def _on_interval(self, kind):
        if self._loading:
            return
        v = self.rows[kind][1].current_data()
        if v is None:
            return
        if int(self.pet.cfg.get(kind + '_min')) != int(v):
            self.pet.set_reminder_minutes(kind, int(v))
        self._refresh_labels()

    def _pick_mode(self, mode):
        self.rb_card.set_checked(mode == 'card')
        self.rb_quiet.set_checked(mode != 'card')
        self._on_format(mode)

    def _on_format(self, mode):
        if self._loading:
            return
        self.pet.set_popup_mode(mode == 'card')

    def showEvent(self, e):
        self.refresh()
        super().showEvent(e)


class ReminderDialog(ui.GlassWindow):
    """可选的定时提醒卡：无边框玻璃片，静静淡入，几秒后自动收起，
    永远不会挡住桌面。备忘录提醒会多显示一段当前笔记。"""

    def __init__(self, pet, kind, text, ontop=True, tid=None):
        super().__init__(REMINDER_TITLES[kind], "山田凉 · 定时提醒",
                         ontop=ontop, width=440, photo='night')
        self.pet = pet
        self.kind = kind
        self.tid = tid
        self.left = POPUP_AUTO_CLOSE
        self.setWindowTitle(REMINDER_NAMES[kind] + " · 山田凉")
        self.setFocusPolicy(Qt.StrongFocus)

        top = QWidget()
        t = QHBoxLayout(top)
        t.setContentsMargins(0, 0, 0, 0)
        t.setSpacing(14)
        avatar = QLabel()
        pm = QPixmap(self.pet.card_portrait(kind))
        if not pm.isNull():
            avatar.setPixmap(pm.scaledToHeight(CARD_ART_H, Qt.SmoothTransformation))
        avatar.setFixedWidth(int(CARD_ART_H * 2 / 3) + 2)
        avatar.setFixedHeight(CARD_ART_H)
        avatar.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
        t.addWidget(avatar, 0, Qt.AlignTop)

        col = QVBoxLayout()
        col.setSpacing(6)
        body = QLabel(text)
        body.setWordWrap(True)
        body.setFont(ui.font(13))
        body.setStyleSheet('color:%s;background:transparent;' % ui.INK)
        col.addWidget(body)
        tip = QLabel(REMINDER_TIPS[kind])
        tip.setWordWrap(True)
        tip.setFont(ui.font(11))
        tip.setStyleSheet('color:%s;background:transparent;' % ui.INK3)
        col.addWidget(tip)
        col.addStretch(1)
        t.addLayout(col, 1)
        self.body.addWidget(top)

        if kind == 'memo':
            note = ui.Note(px=12)
            note.setReadOnly(True)
            # 只列还没勾掉的事：勾掉就等于「别再提醒我」
            note.setPlainText(self.pet.tasks.memo_body(limit=6)
                              or "（备忘录里的待办都做完了）")
            note.setFixedHeight(112)
            note.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            self.body.addWidget(note)

        bottom = QHBoxLayout()
        bottom.setContentsMargins(0, 2, 0, 0)
        bottom.setSpacing(8)
        ok = ui.Button("好，这就去", "primary", h=32, pad=16)
        ok.clicked.connect(self.close)
        bottom.addWidget(ok)
        snooze = ui.Button("%d 分钟后再提醒" % SNOOZE_MINUTES, "ghost", h=32, pad=13)
        snooze.clicked.connect(self.snooze)
        bottom.addWidget(snooze)
        bottom.addStretch(1)
        if kind in ('memo', 'timer'):
            openlist = ui.Button("任务列表", "ghost", h=32, pad=13)
            openlist.clicked.connect(self._open_list)
            bottom.addWidget(openlist)
        self.body.addLayout(bottom)

        self.adjustSize()
        self.setFixedHeight(self.sizeHint().height())
        self._update_count()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(1000)
        self.center_on(dy=-30)

    def _update_count(self):
        # 倒计时放进副标题，底部留给按钮，窄卡片也不会挤成一团
        self.set_subtitle("山田凉 · %d 秒后收起" % max(0, self.left))

    def _tick(self):
        self.left -= 1
        if self.left <= 0:
            self.close()
        else:
            self._update_count()

    def snooze(self):
        self.pet.snooze_reminder(self.kind, self.tid)
        self.close()

    def _open_memo(self):
        self.pet.open_memo()
        self.close()

    def _open_list(self):
        self.pet.open_tasklist()
        self.close()

    def closeEvent(self, e):
        self._timer.stop()
        if self.pet.reminder_dialog is self:
            self.pet.reminder_dialog = None
        e.accept()


def fmt_left(sec):
    """把剩余秒数写成「x 分 / x 小时 y 分」，任务列表的徽标用。"""
    sec = max(0, int(sec))
    if sec < 60:
        return "不到 1 分"
    if sec < 3600:
        return "%d 分" % (sec // 60)
    if sec < 86400:
        h, m = int(sec // 3600), int((sec % 3600) // 60)
        return "%d 小时 %d 分" % (h, m) if m else "%d 小时" % h
    return "%d 天" % int(sec // 86400)


def fmt_when(due):
    """绝对时刻：今天 / 明天 用相对说法，其余写月日。"""
    t = time.localtime(due)
    n = time.localtime()
    hm = time.strftime('%H:%M', t)
    if (t.tm_year, t.tm_yday) == (n.tm_year, n.tm_yday):
        return "今天 " + hm
    if (t.tm_year, t.tm_yday) == (n.tm_year, n.tm_yday + 1):
        return "明天 " + hm
    return "%d月%d日 %s" % (t.tm_mon, t.tm_mday, hm)


class _EmptyBox(QWidget):
    """空态：一圈虚线玻璃框 + 两句提示，别让大片空白显得像没画完。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet('background:transparent;')

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(4.0, 3.0, -4.0, -3.0)
        pen = QPen(ui.rgba('#DCE8F7', 66), 1.0)
        pen.setStyle(Qt.DashLine)
        pen.setDashPattern([5, 4])
        p.setPen(pen)
        p.setBrush(ui.rgba('#FFFFFF', 14))
        p.drawRoundedRect(r, 14, 14)


class _Caption(QWidget):
    """分组小标题：雾蓝灰小字，后面拖一条渐隐的发丝线，和面板的分组卡同一种语言。"""

    def __init__(self, text, parent=None):
        super().__init__(parent)
        self._text = text
        self.setFixedHeight(26)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        f = ui.font(10, QFont.Medium, 1.5)
        p.setFont(f)
        w = ui.text_width(f, self._text)
        p.setPen(Qt.NoPen)
        p.setBrush(ui.rgba(ui.ACCENT, 176))
        p.drawRoundedRect(QRectF(6, self.height() / 2.0 - 5, 2.4, 10), 1.2, 1.2)
        p.setPen(ui.rgba(ui.INK, 232))
        p.drawText(QRectF(15, 0, w + 2, self.height()),
                   Qt.AlignLeft | Qt.AlignVCenter, self._text)
        x = 15 + w + 10
        if x < self.width() - 12:
            g = QLinearGradient(QPointF(x, 0), QPointF(self.width() - 6, 0))
            g.setColorAt(0.0, ui.rgba('#DCE8F7', 52))
            g.setColorAt(1.0, ui.rgba('#DCE8F7', 0))
            p.setPen(QPen(QBrush(g), 1.0))
            y = self.height() / 2.0 + 3.0
            p.drawLine(QPointF(x, y), QPointF(self.width() - 6, y))


class TaskRow(QWidget):
    """任务列表里的一行：勾选框 + 正文 + 来源/时间徽标 + 删除键，整行自绘。

    勾掉 = 不再提醒；删除 = 从备忘录里抹掉这一行，或者撤掉这条定时提醒。
    """

    H = 44

    def __init__(self, item, on_toggle, on_delete, parent=None):
        super().__init__(parent)
        self.item = item
        self._on_toggle = on_toggle
        self._on_delete = on_delete
        self._hover = False
        self.setFixedHeight(self.H)
        self.setAttribute(Qt.WA_Hover, True)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(11, 0, 7, 0)
        lay.setSpacing(10)
        self.check = ui.Check(bool(item['done']), 20)
        # 到点响过的定时提醒不能“取消完成”，否则会被重新点着再响一次
        if item['kind'] == 'timer' and item['done']:
            self.check.setEnabled(False)
        self.check.toggled.connect(self._toggle)
        lay.addWidget(self.check, 0, Qt.AlignVCenter)
        lay.addStretch(1)
        self.del_btn = ui.IconButton('close', 22)
        self.del_btn.clicked.connect(lambda: self._on_delete(self.item))
        lay.addWidget(self.del_btn, 0, Qt.AlignVCenter)

        self._text_font = ui.font(13, QFont.Medium)
        self._done_font = ui.font(13)
        self._done_font.setStrikeOut(True)
        self._meta_font = ui.font(10, QFont.Medium)

    def _toggle(self, on):
        self.item['done'] = bool(on)
        self.update()
        self._on_toggle(self.item, on)

    def enterEvent(self, e):
        self._hover = True
        self.update()

    def leaveEvent(self, e):
        self._hover = False
        self.update()

    def meta(self, now=None):
        """右侧徽标：定时提醒给时间，已完成给状态；平时的备忘录待办不加标签。"""
        it = self.item
        if it['kind'] == 'memo':
            return ('已完成', ui.INK3) if it['done'] else ('', ui.INK3)
        if it['done']:
            return '已完成', ui.INK3
        now = time.time() if now is None else now
        left = it['due'] - now
        if it['repeat']:
            return '每天 ' + time.strftime('%H:%M', time.localtime(it['due'])), ui.ACCENT
        if left <= 0:
            return '已到点', ui.ACCENT
        if left < 6 * 3600:
            return fmt_when(it['due']) + ' · 剩 ' + fmt_left(left), ui.ACCENT
        return fmt_when(it['due']), ui.ACCENT

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        r = QRectF(self.rect()).adjusted(6.0, 4.0, -6.0, -5.0)
        done = bool(self.item['done'])
        # 每行是一片薄玻璃小胶囊：平时很淡，悬停时浮起来；勾掉的只剩一点影子
        strength = 0.20 if done else (0.92 if self._hover else 0.55)
        ui.paint_pane(p, r, 12, strength, shadow=not done)

        # 来源点：定时提醒 = 雾蓝，备忘录 = 暖白
        dot = ui.ACCENT if self.item['kind'] == 'timer' else ui.WARM
        dx = self.check.geometry().right() + 6
        p.setPen(Qt.NoPen)
        p.setBrush(ui.rgba(dot, 108 if done else 214))
        p.drawEllipse(QPointF(dx, r.center().y()), 2.6, 2.6)

        x0 = dx + 9
        x1 = self.del_btn.geometry().left() - 7
        meta, color = self.meta()
        badge_w = 0
        if meta:
            p.setFont(self._meta_font)
            badge_w = int(ui.text_width(self._meta_font, meta)) + 20
            br = QRectF(x1 - badge_w, r.center().y() - 9.5, badge_w, 19)
            bg = QLinearGradient(br.topLeft(), br.bottomLeft())
            if done:
                bg.setColorAt(0.0, ui.rgba('#FFFFFF', 30))
                bg.setColorAt(1.0, ui.rgba('#DCE9F8', 16))
                p.setPen(QPen(ui.rgba('#FFFFFF', 52), 1.0))
            else:
                bg.setColorAt(0.0, ui.rgba(ui.ACCENT, 74))
                bg.setColorAt(1.0, ui.rgba(ui.ACCENT, 34))
                p.setPen(QPen(ui.rgba('#CFE4FF', 116), 1.0))
            p.setBrush(QBrush(bg))
            p.drawRoundedRect(br, 9.5, 9.5)
            p.setPen(QPen(ui.rgba(ui.WARM, 26 if done else 56), 1.0))
            p.drawLine(QPointF(br.left() + 9, br.top() + 1.2),
                       QPointF(br.right() - 9, br.top() + 1.2))
            p.setPen(ui.rgba(ui.INK3 if done else '#E9F3FF', 190 if done else 252))
            p.drawText(br, Qt.AlignCenter, meta)

        text_w = max(30.0, x1 - x0 - (badge_w + 10 if badge_w else 0))
        f = self._done_font if done else self._text_font
        p.setFont(f)
        el = QFontMetrics(f).elidedText(self.item['text'], Qt.ElideRight,
                                        int(text_w))
        tr = QRectF(x0, r.top(), text_w, r.height())
        p.setPen(ui.rgba(ui.INK3 if done else ui.INK, 150 if done else 255))
        p.drawText(tr, Qt.AlignLeft | Qt.AlignVCenter, el)


class TaskListWindow(ui.GlassWindow):
    """备忘录待办和所有定时提醒合成的一张清单。

    数据都在 TaskStore 里，面板只负责展示与转发：勾掉不再提醒，删掉就彻底移除。
    """

    MIN_SCROLL = 104
    MAX_SCROLL = 600            # 上限再按屏幕高度收一次，别让面板顶出桌面

    def __init__(self, pet, ontop=True):
        super().__init__('任务列表', '备忘录待办 · 定时提醒 · 勾掉的不再提醒',
                         ontop=ontop, width=470)
        self.pet = pet
        self.store = pet.tasks
        self.setWindowTitle('任务列表 · 山田凉')
        self._sig = None
        self._rows = []
        self._need = 0
        self._items_n = 0

        self.scroll = QScrollArea(self.card)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.viewport().setAutoFillBackground(False)
        self.scroll.setStyleSheet(
            'QScrollArea{background:transparent;border:none;}'
            'QScrollArea>QWidget>QWidget{background:transparent;}'
            'QScrollBar:vertical{width:6px;margin:8px 1px 8px 0;background:transparent;}'
            'QScrollBar::handle:vertical{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,'
            'stop:0 rgba(214,230,248,104),stop:1 rgba(160,190,226,74));'
            'border-radius:3px;min-height:34px;}'
            'QScrollBar::handle:vertical:hover{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,'
            'stop:0 rgba(226,240,255,168),stop:1 rgba(180,206,240,132));}'
            'QScrollBar::add-line,QScrollBar::sub-line{height:0;width:0;}'
            'QScrollBar::add-page,QScrollBar::sub-page{background:transparent;}')
        self.holder = QWidget()
        self.holder.setStyleSheet('background:transparent;')
        self.rows = QVBoxLayout(self.holder)
        self.rows.setContentsMargins(0, 2, 4, 2)
        self.rows.setSpacing(6)
        self.scroll.setWidget(self.holder)
        self.body.addWidget(self.scroll, 1)

        foot = QHBoxLayout()
        foot.setContentsMargins(0, 4, 0, 0)
        foot.setSpacing(8)
        memo = ui.Button('写备忘录', 'ghost', h=32, pad=14, px=12)
        memo.clicked.connect(self.pet.open_memo)
        foot.addWidget(memo)
        sched = ui.Button('新建定时提醒', 'ghost', h=32, pad=14, px=12)
        sched.clicked.connect(self.pet.open_schedule)
        foot.addWidget(sched)
        foot.addStretch(1)
        close = ui.Button('关闭', 'primary', h=32, pad=20, px=12)
        close.clicked.connect(self.close)
        foot.addWidget(close)
        self.body.addLayout(foot)

        self._tick = QTimer(self)
        self._tick.timeout.connect(self._on_tick)
        self._tick.start(1000)
        self.refresh()

    # -- build -------------------------------------------------------------
    def _clear(self):
        while self.rows.count():
            it = self.rows.takeAt(0)
            w = it.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()
        self._rows = []
        self._need = 0
        self._items_n = 0

    def _caption(self, text):
        lab = _Caption(text)
        self.rows.addWidget(lab)
        self._need += 26
        self._items_n += 1

    def _spacer(self, h):
        sp = QWidget()
        sp.setFixedHeight(h)
        sp.setStyleSheet('background:transparent;')
        self.rows.addWidget(sp)
        self._need += h
        self._items_n += 1

    def _add(self, item):
        row = TaskRow(item, self._toggle, self._delete)
        self.rows.addWidget(row)
        self._rows.append(row)
        self._need += TaskRow.H
        self._items_n += 1

    def _empty(self):
        box = _EmptyBox()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 18, 0, 18)
        v.setSpacing(6)
        a = QLabel('还没有任务')
        a.setFont(ui.font(13))
        a.setAlignment(Qt.AlignCenter)
        a.setStyleSheet('color:%s;background:transparent;' % ui.INK)
        v.addWidget(a)
        b = QLabel('写一条备忘录，或者新建一个定时提醒')
        b.setFont(ui.font(11))
        b.setAlignment(Qt.AlignCenter)
        b.setStyleSheet('color:%s;background:transparent;' % ui.INK3)
        v.addWidget(b)
        self.rows.addWidget(box)
        self._need += 104
        self._items_n += 1

    def refresh(self):
        self._sig = self.store.signature()
        self._clear()
        items = self.store.items()
        todo_t = [i for i in items if i['kind'] == 'timer' and not i['done']]
        todo_m = [i for i in items if i['kind'] == 'memo' and not i['done']]
        done = [i for i in items if i['done']]
        if todo_t or todo_m:
            self._caption('待办 %d' % (len(todo_t) + len(todo_m)))
            for i in todo_t + todo_m:
                self._add(i)
        if done:
            if todo_t or todo_m:
                self._spacer(4)
            self._caption('已完成 %d' % len(done))
            for i in done:
                self._add(i)
        if not (todo_t or todo_m or done):
            self._empty()
        self.rows.addStretch(1)
        self._resize_to_content(len(todo_t) + len(todo_m), len(done))

    def _resize_to_content(self, todo, done):
        # 窗口高度直接按卡片内各段算好：标题区 46 + 上下留白 + 清单 + 底部按钮行。
        # 刚建出来的行还没有 layout hint（show 时是 0），所以自己累加高度，别用 sizeHint。
        need = self._need + max(0, self._items_n - 1) * 6 + 4
        # 清单尽量一次显示完，只有真装不下（或屏幕太矮）才滚动
        screen_h = QApplication.primaryScreen().availableGeometry().height()
        cap = max(self.MIN_SCROLL, min(self.MAX_SCROLL, screen_h - 240))
        h = max(self.MIN_SCROLL, min(cap, need))
        # 行是定高的，滚动区一旦比内容矮，Qt 会把 holder 压扁、行与行叠在一起；
        # 给 holder 一个最小高度，超出的部分就正常出现滚动条。
        self.holder.setMinimumHeight(int(need))
        self.scroll.setFixedHeight(int(h))
        self.set_subtitle('待办 %d · 已完成 %d' % (todo, done))
        self.setFixedHeight(int(self.M * 2 + 20 + 46 + 12 + h + 12 + 36 + 22))

    # -- actions -----------------------------------------------------------
    def _toggle(self, item, on):
        if item['kind'] == 'memo':
            self.store.set_memo_done(item.get('line', -1), item['text'], on)
        else:
            self.store.set_timer_done(item['id'], on)
        self.pet.on_tasks_changed('done' if on else 'undo')

    def _delete(self, item):
        text = item['text']
        if len(text) > 16:
            text = text[:15] + '…'
        if item['kind'] == 'memo':
            ok = ui.ask_confirm('删除任务', '「%s」\n删掉后备忘录里这一行也会一起消失，不能撤销。'
                                % text, '删除')
        else:
            ok = ui.ask_confirm('删除任务', '「%s」\n删掉后这条提醒不会再响。'
                                % text, '删除')
        if not ok:
            return
        if item['kind'] == 'memo':
            self.store.delete_memo(item.get('line', -1), item['text'])
        else:
            self.store.remove_timer(item['id'])
        self.pet.on_tasks_changed('delete')

    def _on_tick(self):
        if self.store.signature() != self._sig:
            self.refresh()
            return
        for r in self._rows:
            if r.item['kind'] == 'timer' and not r.item['done']:
                r.update()

    def showEvent(self, e):
        self.refresh()
        super().showEvent(e)

    def closeEvent(self, e):
        self._tick.stop()
        if getattr(self.pet, 'tasklist', None) is self:
            self.pet.tasklist = None
        super().closeEvent(e)


def _phys_to_logical(rect):
    """Win32 给的是物理像素；Qt 用逻辑像素，按屏幕缩放比换算一次。"""
    try:
        sc = QApplication.primaryScreen()
        f = float(sc.devicePixelRatio()) if sc is not None else 1.0
        if f <= 0:
            f = 1.0
        p = QPoint(int((rect.left() + rect.right()) / 2 / f), int((rect.top() + rect.bottom()) / 2))
        s2 = QApplication.screenAt(p)
        if s2 is not None and abs(s2.devicePixelRatio() - f) > 0.01:
            f = float(s2.devicePixelRatio())
        return QRect(int(rect.left() / f), int(rect.top() / f),
                     max(1, int(rect.width() / f)), max(1, int(rect.height() / f)))
    except Exception:
        return QRect(rect)


def _win_frame_rect(hwnd, scale=1.0):
    """窗口"看得见"的边框，换算到本程序用的坐标里。

    - Win32 的窗口矩形含一圈看不见的拖拽/缩放边（不同程序粗细不一样，现代应用更粗），
      拿外框去对齐，就会有的窗口刚好贴住、有的留几像素缝 —— 所以优先用 DWM 的
      可见边框（DWMWA_EXTENDED_FRAME_BOUNDS）。
    - DWM 报的是物理像素，本程序（缩放感知关掉时）用的是逻辑像素，差一个屏幕缩放比；
      scale 由 Pet 用自己窗口的 DWM 框 / Win32 框实测出来（见 Pet._win_scale）。
    """
    u = ctypes.windll.user32
    r = (ctypes.c_long * 4)()
    try:
        if ctypes.windll.dwmapi.DwmGetWindowAttribute(
                ctypes.c_void_p(int(hwnd)), 9, ctypes.byref(r), ctypes.sizeof(r)) == 0:
            L, T, R, B = r[0] / scale, r[1] / scale, r[2] / scale, r[3] / scale
            if R > L and B > T:
                return L, T, R, B
    except Exception:
        pass
    if u.GetWindowRect(ctypes.c_void_p(int(hwnd)), ctypes.byref(r)) == 0:
        return None
    return r[0], r[1], r[2], r[3]


# ---------------- macOS ----------------
# 苹果上不用 Win32：窗口枚举 / 边框改走 Quartz（pyobjc-framework-Quartz）。
# Quartz 报的坐标本来就是"点"的逻辑坐标，跟 Qt 这边一致，不用像 Windows 那样
# 再按屏幕缩放比折一次。没装 pyobjc 也能跑，只是不贴应用窗口，只贴屏幕边。
try:
    import Quartz as _CG            # noqa: N816
except Exception:
    _CG = None


def _mac_window_list(own_pid=None):
    """屏幕上的普通应用窗口，顺序就是 z 序（最上面那个在最前）。"""
    if _CG is None:
        return []
    try:
        infos = _CG.CGWindowListCopyWindowInfo(
            _CG.kCGWindowListOptionOnScreenOnly
            | _CG.kCGWindowListExcludeDesktopElements,
            _CG.kCGNullWindowID) or []
    except Exception:
        return []
    out = []
    for info in infos:
        try:
            if int(info.get('kCGWindowLayer', 0)) != 0:      # 只认普通应用窗口
                continue
            num = int(info.get('kCGWindowNumber', 0))
            pid = int(info.get('kCGWindowOwnerPID', 0))
            if own_pid is not None and pid == own_pid:
                continue                                    # 自己（桌宠窗口）
            b = info.get('kCGWindowBounds') or {}
            L, T = int(b['X']), int(b['Y'])
            W, H = int(b['Width']), int(b['Height'])
            if W < 120 or H < 80:
                continue
            out.append((num, QRect(L, T, W, H)))
        except Exception:
            continue
    return out


def _mac_win_rect(num):
    """某个窗口现在在哪；窗口关掉 / 最小化 / 太小就返回 None。"""
    if _CG is None or not num:
        return None
    try:
        infos = _CG.CGWindowListCopyWindowInfo(
            _CG.kCGWindowListOptionIncludingWindow, int(num)) or []
    except Exception:
        return None
    for info in infos:
        try:
            if int(info.get('kCGWindowNumber', 0)) != int(num):
                continue
            if int(info.get('kCGWindowLayer', 0)) != 0:
                continue
            b = info.get('kCGWindowBounds') or {}
            L, T = int(b['X']), int(b['Y'])
            W, H = int(b['Width']), int(b['Height'])
            if W < 120 or H < 80:
                return None
            return QRect(L, T, W, H)
        except Exception:
            continue
    return None


def list_app_windows(own_hwnd=0, scale=1.0):
    """桌面上能被"收纳"的窗口：可见、有标题、不是最小化、不是工具窗/系统壳/自己。

    返回逻辑坐标下的 QRect 列表（已排除自己、桌面、任务栏）。
    """
    if sys.platform == 'darwin':
        return _mac_window_list(os.getpid())
    if sys.platform != 'win32':
        return []
    out = []
    user32 = ctypes.windll.user32
    dwm = getattr(ctypes.windll, 'dwmapi', None)
    shell = {'Progman', 'Shell_TrayWnd', 'WorkerW', 'Windows.UI.Core.CoreWindow',
             'ApplicationFrameWindow_Shell'}
    try:
        hwnds = []

        @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        def _cb(hwnd, _lparam):
            hwnds.append(hwnd)
            return True

        user32.EnumWindows(_cb, None)
        pid_self = ctypes.windll.kernel32.GetCurrentProcessId()
        for hwnd in hwnds:
            try:
                if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
                    continue
                if user32.GetWindowTextLengthW(hwnd) <= 0:
                    continue
                pid = ctypes.c_ulong(0)
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if pid.value == pid_self:
                    continue
                ex = user32.GetWindowLongW(ctypes.c_void_p(hwnd), -20)  # GWL_EXSTYLE
                if int(ex) & 0x00000040 or int(ex) & 0x00000080:        # 不可见工具窗 / 工具窗
                    continue
                buf = ctypes.create_unicode_buffer(64)
                user32.GetClassNameW(hwnd, buf, 64)
                if buf.value in shell:
                    continue
                if dwm is not None:                                  # UWP 幽灵窗
                    cloaked = ctypes.c_int(0)
                    if dwm.DwmGetWindowAttribute(ctypes.c_void_p(hwnd), 14,
                                                ctypes.byref(cloaked), 4) == 0 and cloaked.value:
                        continue
                rc = _win_frame_rect(hwnd, scale)
                if rc is None:
                    continue
                L, T, R, B = rc
                if R - L < 120 or B - T < 80:                        # 太小的不算窗口
                    continue
                q = QRect(int(L), int(T), max(1, int(R - L)), max(1, int(B - T)))
                out.append((int(hwnd), q))
            except Exception:
                continue
    except Exception:
        return out
    return out


def topmost_app_window(own_hwnd=0, scale=1.0):
    """桌面上"最上面那个"应用窗口（EnumWindows 的顺序就是 z 序，从顶往下）。

    只认第一个能收纳的窗口：被别的窗口压住的那些不参与吸附判定。
    """
    for hwnd, rc in list_app_windows(own_hwnd, scale):
        return hwnd, rc
    return None


def covers_work_area(rc, area):
    """窗口是不是把可用桌面铺满了（最大化 / 全屏）——这种窗口没有"边"可贴。"""
    if rc is None or area is None:
        return False
    pad = EDGE_WIN_FS_PAD
    return (rc.left() <= area.left() + pad and rc.top() <= area.top() + pad
            and rc.right() >= area.right() - pad
            and rc.bottom() >= area.bottom() - pad)


def _win_rect(hwnd, scale=1.0):
    """单个窗口的当前位置（本程序坐标）；窗口没了 / 最小化 / 太小就返回 None。"""
    if sys.platform == 'darwin':
        return _mac_win_rect(hwnd)
    if sys.platform != 'win32' or not hwnd:
        return None
    try:
        u = ctypes.windll.user32
        h = ctypes.c_void_p(int(hwnd))
        if not u.IsWindow(h) or not u.IsWindowVisible(h) or u.IsIconic(h):
            return None
        rc = _win_frame_rect(hwnd, scale)
        if rc is None:
            return None
        L, T, R, B = rc
        if R - L < 120 or B - T < 80:
            return None
        return QRect(int(L), int(T), max(1, int(R - L)), max(1, int(B - T)))
    except Exception:
        return None


class MicButton(QWidget):
    """对话条上的麦克风键：自绘，不用任何系统图标。"""

    clicked = pyqtSignal()

    def __init__(self, parent=None, size=36):
        super().__init__(parent)
        self._hover = False
        self._rec = False
        self._phase = 0.0
        self.setFixedSize(size, size)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._pulse)

    def set_rec(self, on):
        self._rec = bool(on)
        if on:
            self._timer.start(60)
        else:
            self._timer.stop()
            self._phase = 0.0
        self.update()

    def _pulse(self):
        self._phase += 0.18
        self.update()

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
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)

        base = QColor(255, 255, 255, 26)
        edge = QColor(140, 185, 239, 90)
        if self._hover:
            base = QColor(255, 255, 255, 46)
            edge = QColor(140, 185, 239, 150)
        if self._rec:
            k = 0.5 + 0.5 * math.sin(self._phase)
            base = QColor(140, 185, 239, int(60 + 70 * k))
            edge = QColor(191, 218, 250, 220)
        p.setPen(QPen(edge, 1.2))
        p.setBrush(QBrush(base))
        p.drawEllipse(r)

        col = QColor(252, 245, 232, 245)
        p.setPen(QPen(col, 1.7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        cx, cy = r.center().x(), r.center().y()
        # 话筒本体：一个小胶囊
        p.drawRoundedRect(QRectF(cx - 3.8, cy - 9.6, 7.6, 12.6), 3.8, 3.8)
        # 支架：半圆 + 立杆 + 底座
        p.drawArc(QRectF(cx - 7.8, cy - 6.4, 15.6, 14.8), 200 * 16, 140 * 16)
        p.drawLine(QPointF(cx, cy + 8.2), QPointF(cx, cy + 11.0))
        p.drawLine(QPointF(cx - 3.6, cy + 11.0), QPointF(cx + 3.6, cy + 11.0))


class ListenThread(QThread):
    """在后台录一句话，别让界面卡住。"""

    done = pyqtSignal(str, str)

    def __init__(self, voice, parent=None):
        super().__init__(parent)
        self.voice = voice

    def run(self):
        try:
            self.done.emit(self.voice.listen(), '')
        except Exception as e:
            self.done.emit('', str(e))


class WarmThread(QThread):
    """后台把语音模型先热起来，第一次点麦克风就不用干等。"""

    def __init__(self, voice, parent=None):
        super().__init__(parent)
        self.voice = voice
        self.ok = False

    def run(self):
        try:
            self.voice.load()
            self.ok = True
        except Exception:
            self.ok = False


class AskThread(QThread):
    """把一句话交给对话层，回来再显示——接模型后一次要等一两秒，不能卡住界面。"""

    done = pyqtSignal(str, str)      # (答复, 错误)

    def __init__(self, chat, text, parent=None):
        super().__init__(parent)
        self.chat = chat
        self.text = text

    def run(self):
        try:
            r = self.chat.handle(self.text) or ''
            self.done.emit(r, '')
        except Exception as e:
            self.done.emit('', str(e))


class ChatBar(ui.GlassWindow):
    """贴着角色头顶的一条对话输入框：写一句，回一句。

    不用系统原生的输入框外观，输入区还是 ui.Field 的那片深色雾玻璃；
    整条卡片跟着桌宠走，角色挪到哪儿，它就出现在哪儿的头顶。
    """

    def __init__(self, pet):
        super().__init__(title='', ontop=True, width=400, radius=20, photo='rain')
        self.pet = pet
        self._off = None            # 用户拖过之后记住相对角色的位置
        self._moved = False
        row = QWidget(self.card)
        h = QHBoxLayout(row)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(7)

        self.field = ui.Field(row, px=13, h=36, radius=12)
        self.field.setPlaceholderText('跟凉说点什么…')
        self.field.returnPressed.connect(self._send)
        h.addWidget(self.field, 1)

        self.voice = pet.voice
        self._th = None
        self.mic = MicButton(row)
        self.mic.clicked.connect(self._listen)
        h.addWidget(self.mic)

        self.btn = ui.Button('说', 'primary', row, h=36, pad=15, px=13)
        self.btn.clicked.connect(self._send)
        h.addWidget(self.btn)

        # 叉：不用系统的关闭按钮，还是这一颗淡到几乎看不见的小 ×
        self.close_btn = ui.IconButton('close', 24, row)
        self.close_btn.clicked.connect(self.close)
        h.addWidget(self.close_btn, 0, Qt.AlignVCenter)
        self.body.addWidget(row)

        self.hint = QLabel('回车发送 · Esc 收起 · 可以按住这条卡片拖动')
        self.hint.setFont(ui.font(10))
        self.hint.setStyleSheet('color:%s;background:transparent;' % ui.INK3)
        self.body.addWidget(self.hint)
        self.setFixedWidth(400 + self.M * 2)

        # 空白处和底部提示都能拖：输入框自己要选字，不做拖动区
        self._drag_targets = [self.card, self.hint]
        for w in self._drag_targets:
            w.installEventFilter(self)
            w.setCursor(Qt.SizeAllCursor)

    def eventFilter(self, obj, ev):
        r = super().eventFilter(obj, ev)
        if obj in self._drag_targets and ev.type() == QEvent.MouseButtonRelease:
            self._moved = True
        return r

    def closeEvent(self, e):
        if self._moved:
            self._off = (self.x() - self.pet.x(), self.y() - self.pet.y())
        super().closeEvent(e)

    # -- 语音 --------------------------------------------------------------
    def _listen(self):
        if self._th is not None:
            return
        if not self.voice.available():
            self.hint.setText('语音没装好，先打字')
            return
        self.mic.set_rec(True)
        self.hint.setText('在听……说完停一下就好')
        self._th = ListenThread(self.voice, self)
        self._th.done.connect(self._heard)
        self._th.start()

    def _heard(self, text, err):
        self.mic.set_rec(False)
        self._th = None
        if err:
            self.hint.setText('录音出错了：%s' % err[:28])
            return
        if not text:
            self.hint.setText('没听清，再说一次？')
            return
        self.hint.setText('听成：「%s」· 回车发送' % text[:18])
        self.field.setText(text)
        self.field.setFocus()
        self.field.setCursorPosition(len(text))

    def show_near(self, pet):
        """落在角色头顶；顶不下就翻到脚下，左右不越出屏幕。

        用户手动拖过之后，就按那个相对位置走，别再跳回头顶。
        """
        self.adjustSize()
        scr = pet.screen_rect()
        if self._off is not None:
            gx = pet.x() + self._off[0]
            gy = pet.y() + self._off[1]
        else:
            gx = pet.x() + pet.width() // 2 - self.width() // 2
            gy = pet.y() - self.height() + 26          # 让投影边距压在头上
            if gy < scr.top() + 4:
                gy = pet.y() + pet.height() - 26
        gx = max(scr.left() + 4, min(gx, scr.right() - self.width() - 4))
        gy = max(scr.top() + 4, min(gy, scr.bottom() - self.height() - 4))
        self.move(int(gx), int(gy))
        self.show()
        self.raise_()
        self.activateWindow()
        self.field.setFocus()
        self.field.selectAll()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.close()
            return
        super().keyPressEvent(e)

    def _send(self):
        t = self.field.text().strip()
        self.field.clear()
        if not t:
            self.close()
            return
        self.pet.chat_say(t)


class Pet(QWidget):
    def __init__(self):
        super().__init__()
        self.cfg = self.load_cfg()
        self.outfit = self.cfg.get('outfit', 'school')
        # 卡片底图：设置里选的那张（或用户上传的）对所有卡片生效
        ui.set_card_bg(self.cfg.get('card_bg'), self.cfg.get('card_bg_img'))

        # ---- load every frame once; cache scaled copy + shadow once ----
        self.pix = {}          # (key, name) -> QPixmap (original)
        self.scaled_cache = {}
        self.shadow_cache = {}
        self.mix_cache = {}             # pre-composited crossfade frames
        self.EXPRS = {}
        self.have_pose = set()          # {(outfit, 'stand'|'sit')}
        for outfit, pre in OUTFIT_PREFIX.items():
            for pose in ('stand', 'sit'):
                key = pre + pose
                names = ['normal'] + [f'blink_{i}' for i in range(BLINK_N)]
                for n in names:
                    p = res_path(f'{key}_{n}.png')
                    if os.path.exists(p):
                        self.pix[(key, n)] = QPixmap(p)
                if (key, 'normal') not in self.pix:
                    continue                      # outfit/pose has no artwork yet
                exprs = []
                if pose == 'stand':
                    for n in ('sleepy', 'blush', 'surprised', 'speechless',
                              'angry', 'bored', 'star', 'happy'):
                        p = res_path(f'{key}_{n}.png')
                        if os.path.exists(p):
                            self.pix[(key, n)] = QPixmap(p)
                            exprs.append(n)
                            # 表情自己的闭眼图：没有就沿用 normal 的眨眼帧，
                            # 有的话眨眼时嘴和腮红不会跳回平常脸
                            pb = res_path(f'{key}_{n}_blink.png')
                            if os.path.exists(pb):
                                self.pix[(key, n + '_blink')] = QPixmap(pb)
                self.EXPRS[key] = ['normal'] + exprs
                self.have_pose.add((outfit, pose))
        self.outfits = [o for o, _ in OUTFIT_PREFIX.items() if (o, 'stand') in self.have_pose]
        if not self.outfits:
            self.outfits = ['school']
        if self.outfit not in self.outfits:
            self.outfit = self.outfits[0]

        # peek alignment params measured by build_sprites.py (falls back to constants)
        self.peek_params = {}
        try:
            with open(res_path('manifest.json'), 'r', encoding='utf-8') as f:
                man = json.load(f)
            for k, v in man.items():
                if isinstance(v, dict) and ('fist_f' in v or 'head_scale' in v):
                    self.peek_params[k] = v
        except Exception:
            pass

        # grabbed poses: scale only — the tilt is animated live, never baked in
        self.grab_cache = {}
        for outfit, pre in OUTFIT_PREFIX.items():
            gp = res_path(f'{pre}stand_grab.png')
            if not os.path.exists(gp):
                continue
            pm = self._fit(QPixmap(gp))
            self.grab_cache[outfit] = (pm, self._make_shadow(pm))

        # whole-body action frames used by the 动作 menu (guitar 2 frames, the
        # rest 1): a missing file just means that action is hidden for the outfit
        self.body_cache = {}       # (outfit, name) -> (scaled pixmap, shadow)
        frame_names = sorted({n for group in ACTION_FRAMES.values() for n in group})
        for outfit, pre in OUTFIT_PREFIX.items():
            stand_pm = self.scaled(pre + 'stand', 'normal')[0]
            ref_h = self._alpha_height(stand_pm)
            for nm in frame_names:
                p = res_path(f'{pre}stand_{nm}.png')
                if not os.path.exists(p):
                    continue
                pm = self._fit(QPixmap(p))
                # The bass frames live on a wider 860x1100 canvas; scaling them by
                # the shared factor alone makes the character ~8% taller, so the pet
                # visibly grows the moment she picks up the bass. Normalise every
                # action frame to the standing body height instead.
                hh = self._alpha_height(pm)
                # Walk frames are exempt: build_walk.py already matched them to the
                # standing sprite by hair width and laid every pose on one ground
                # line, so their height differences ARE the gait's bob (low at
                # "down", high at "passing"). Normalising them to the standing
                # height would flatten exactly that and make the walk look like a
                # slide. Every other action frame keeps the old correction.
                if not nm.startswith('walk_') and ref_h and hh and abs(hh - ref_h) > 2:
                    k = ref_h / float(hh)
                    pm = pm.scaled(max(1, int(round(pm.width() * k))),
                                   max(1, int(round(pm.height() * k))),
                                   Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
                self.body_cache[(outfit, nm)] = (pm, self._make_shadow(pm))

        # peek poses: precompute rotated/flipped variants for each screen edge (once)
        self.peek_cache = {}
        self.peek_bbox = {}        # (label, edge) -> (minx, maxx, miny, maxy) of drawn pixels
        for outfit, pre in OUTFIT_PREFIX.items():
            pk_path = res_path(f'{pre}stand_peek.png')
            if not os.path.exists(pk_path):
                continue
            self._build_peek(pre + 'peek', QPixmap(pk_path), outfit)

        # 屏幕边缘探头：素材约定是"一张左侧被裁掉的探头图"，右边那次镜像就得到
        # 另一侧。哪个服装有这张图，那个服装贴边时就换成探头；没有就退回旧趴边图。
        self.edge_peek = {}            # outfit -> {'left': (pm, sh), 'right': (pm, sh)}
        for outfit, pre in OUTFIT_PREFIX.items():
            ep = res_path(f'{pre}stand_peek_edge.png')
            if not os.path.exists(ep):
                continue
            src = QPixmap(ep)
            if src.isNull() or src.width() <= 0:
                continue
            w = EDGE_PEEK_SIZES.get(outfit, EDGE_PEEK_W)
            h = max(1, int(round(src.height() * (float(w) / src.width()))))
            pm = src.scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            mir = pm.transformed(QTransform().scale(-1, 1), Qt.SmoothTransformation)
            self.edge_peek[outfit] = {
                'left': (pm, self._make_shadow(pm)),
                'right': (mir, self._make_shadow(mir)),
            }
        self._pk_t0 = 0.0              # 探头动作的时间原点
        self._pk_last = None           # 上一帧时刻（用于一阶缓动的 dt）
        self._pk_amt = 0.0             # 当前探出量 0..1
        self._pk_hv = 0.0              # 悬停包络 0..1
        self._pk_hover = False
        self._pk_hover_at = 0.0
        self._pk_duck_at = 0.0         # 下一次缩回屏后
        self._pk_duck_until = 0.0      # 躲在屏后的截止时刻
        self._pk_node = None           # 上一帧立绘矩形 (x, y, w, h)，窗口坐标
        # 贴底（任务栏 / 窗口上下沿）的悬停星光：规矩跟左右探头一样，鼠标摸上来才爆星
        self._bd_hv = 0.0              # 悬停包络 0..1
        self._bd_hover = False
        self._bd_hover_at = 0.0        # 接触的那一下
        self._bd_last = None           # 上一帧时刻（一阶缓动用）

        # ---- eye rig: pupil sprite per eye + the colours used to repaint its hole ----
        self.eyes = {}
        self.eye_dx = 0.0
        self.eye_dy = 0.0
        try:
            with open(res_path('eyes.json'), 'r', encoding='utf-8') as f:
                edata = json.load(f)
        except Exception:
            edata = {}
        for k, v in edata.items():
            lst = []
            for e in v.get('eyes', []):
                pth = res_path(e['file'])
                if not os.path.exists(pth):
                    lst = []
                    break
                lst.append({'pm': QPixmap(pth), 'x': e['x'], 'y': e['y'],
                            'cx': e['cx'], 'cy': e['cy'], 'rx': e['rx'], 'ry': e['ry'],
                            'top': QColor(*e['top']), 'bottom': QColor(*e['bottom']),
                            'maxdx': e['maxdx'], 'maxdy': e['maxdy']})
            if len(lst) == 2:
                self.eyes[k] = lst

        # ---- animation / expression state ----
        self.pose = 'stand'
        self.expr = 'normal'
        self.prev_expr = None
        self.mix = 1.0                                  # crossfade progress prev->expr
        self.expr_left = self._expr_gap()    # low-frequency switching
        self.blink_active = False
        self.blink_i = 0
        self.blink_tick = 0
        self.t = 0.0                                    # legacy 30fps phase (logic only)
        self._t0 = time.perf_counter()                   # real-time clock for smooth motion
        self.ear_twitch_at = None                       # perf_counter timestamp of a flick
        self.ear_twitch_next = self._t0 + random.uniform(*EAR_TWITCH_GAP)
        # pre-rendered sway frames: (outfit, expr, size) -> {amp index: QPixmap}
        self._sway_group = None
        self._sway_frames = {}
        self._ear_cache = {}          # (id(pm), w, h) -> [(cx, ey, halfw, reach)]

        self.grabbing = False                           # long-press drag -> "being lifted"
        self.grab_ang = 0.0                             # live swing angle (deg)
        self.grab_vel = 0.0
        self.grab_drive = 0.0                           # swing pushed by cursor motion
        self._last_mx = None
        self.land_left = 0                              # squash-and-stretch after being put down
        self._grab_timer = QTimer(self)
        self._grab_timer.setSingleShot(True)
        self._grab_timer.timeout.connect(self._start_grab)
        self.edge = None                                # docked edge: left/right/bottom / None
        self.dock_win = None                            # 吸到的应用窗口 hwnd（软件窗口边缘吸附）
        self._dw_dy = 0                                 # 相对窗口顶部的偏移，窗口移动时跟着走
        self._dw_lost = 0                               # 目标窗口失效的累计时间
        self._dw_next = 0.0                             # 下一次问窗口位置的时间（按时间节流）
        self._dw_prev = 0.0                             # 上一次问到窗口位置的时间
        self._dw_moved_at = 0.0                         # 窗口最近一次移动的时间（决定要不要提帧）
        self._topmost_tick = 0

        self.action = None          # None | 'sit' | 'play' | 'drink' | 'read' | 'music' | 'game'
        self.action_tick = 0        # frame phase inside the running action
        self.action_left = 0        # logic ticks until it returns to standing
        self.action_t0 = 0.0        # 动作开始时的真实时间，动效的相位从这里算
        self._fade_prev = None      # 正在淡出的上一帧（残影），换动作时留住画面
        self._fade_t0 = 0.0
        self.idle_gap = 0           # logic ticks of rest before the next idle pose
        self.last_idle = None       # so the same idle pose never plays twice in a row

        # walking: float position accumulator + counted steps (see begin_walk)
        self.walk_dir = 1               # +1 right, -1 left
        self.walk_left = 0.0            # screen px still to travel
        self.walk_pos = 0.0             # float x, so 60 fps moves never lose a pixel
        self.walk_steps_left = 0
        self.walk_step_left = 0.0       # seconds left in the current step
        self.walk_frame = 0
        self.walk_settle = 0.0
        self.walk_last = 0.0

        self.bubble_text = ""
        self.bubble_alpha = 0.0
        self.bubble_left = 0
        self.stand_hold = 0                             # manual stand-up pauses idle poses
        self.memo = None                                # created lazily on first open
        self.settings = None                            # reminder settings panel
        self.reminder_dialog = None                     # at most one timed popup at a time
        self.tasklist = None                            # task list panel
        self.look = None                                # 外观设置面板
        self.model_panel = None                         # 对话模型设置面板
        self._ask_seq = 0                               # 对话线程的序号，防止旧答复盖新答复
        self._ask_pending = None
        # 备忘录待办与定时提醒都归任务列表管，读/写备忘录走 Pet 的两个小方法，
        # 这样任务面板和已经打开的备忘录窗口永远同步。
        self.tasks = TaskStore(TASKS_PATH, self.memo_text, self.write_memo)
        self.chat = pet_chat.PetChat(self)              # 对话层：听话 + 办事
        self.chatbar = None                             # 懒建的输入条
        self.voice = pet_voice.Voice(res_path('sherpa-zh'))
        self._warm = None
        QTimer.singleShot(2500, self._warm_voice)
        self._menu = None                               # custom glass menu popup

        self.dragging = False
        self.drag_offset = QPoint()
        self.press_pos = QPoint()
        self.moved = False

        # facing: +1 draws the sprite as-is (leaning to the viewer's left),
        # -1 mirrors it. _face_mix eases between the two so crossing the middle
        # of the screen looks like a small pivot, not a hard flip.
        self.face = 1
        self._face_from = 1.0
        self._face_mix = 1.0
        self._face_t0 = -1.0

        # ---- window ----
        flags = Qt.FramelessWindowHint | Qt.Tool
        if self.cfg['ontop']:
            flags |= Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WA_TranslucentBackground)
        if sys.platform == 'darwin':
            # macOS 上 Qt.Tool 就是 NSPanel，默认"本程序失焦就隐藏" —— 桌宠几乎一直
            # 处于失焦状态，不关掉这一条她会一换应用就消失。同时别抢焦点。
            try:
                self.setAttribute(Qt.WA_MacAlwaysShowToolWindow, True)
            except Exception:
                pass
            self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setWindowOpacity(self.cfg['opacity'] / 100.0)
        self.setWindowTitle("猫耳山田凉桌宠")
        self.setCursor(Qt.OpenHandCursor)
        self.setFixedSize(WIN_W, WIN_H)

        screen = QApplication.primaryScreen().availableGeometry()
        x = self.cfg['x'] if self.cfg['x'] is not None else screen.width() - WIN_W - 30
        y = self.cfg['y'] if self.cfg['y'] is not None else screen.height() - WIN_H - 30
        self.move(int(x), int(y))
        self.update_facing(instant=True)
        self.show()

        self.build_timers()
        self.build_reminders()
        self.build_tray()
        # NOTE: intentionally no proactive greeting bubble

    # ---------------- config ----------------
    def load_cfg(self):
        try:
            with open(CONFIG, 'r', encoding='utf-8') as f:
                c = json.load(f)
            for k, v in DEFAULT_CFG.items():
                c.setdefault(k, v)
            for old in ('size', 'lively'):   # 旧版的三档字段，已经不用了
                c.pop(old, None)
            return c
        except Exception:
            return dict(DEFAULT_CFG)

    def save_cfg(self):
        if self.edge is None:
            pos = (self.x(), self.y())
        else:
            pos = (self.cfg.get('x'), self.cfg.get('y'))
        self.cfg.update({'opacity': round(self.windowOpacity() * 100),
                         'ontop': bool(self.windowFlags() & Qt.WindowStaysOnTopHint),
                         'outfit': self.outfit, 'x': pos[0], 'y': pos[1]})
        try:
            with open(CONFIG, 'w', encoding='utf-8') as f:
                json.dump(self.cfg, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    # ---------------- facing ----------------
    def screen_rect(self):
        """她现在站的那块屏幕的可用区域。

        以前所有边界判断都写死 primaryScreen()，于是把桌宠拖到副屏时，
        "离主屏右边缘还有多远"算出来是个负数，立刻被判成贴着右边，
        松手就被吸回主屏——表现就是"挪不到副屏去"。统一改成跟着人走。
        """
        scr = QApplication.screenAt(self.frameGeometry().center())
        if scr is None:
            scr = QApplication.primaryScreen()
        return scr.availableGeometry()

    def update_facing(self, instant=False):
        """Turn the body toward the middle of the screen she is standing on.

        Right half: draw as-is (the art already leans to the viewer's left, i.e.
        back toward the centre). Left half: mirror. A little hysteresis around the
        midline stops it from flickering when the pet is parked right on the seam.

        While walking the body faces the way she travels instead; begin_walk sets
        that direction and _end_walk hands control back here.

        The reference is the screen the window actually sits on, so a pet parked
        on a secondary monitor still faces the middle of that monitor instead of
        always pointing at the primary one.
        """
        if getattr(self, 'action', None) == 'walk':
            return
        cx = self.x() + WIN_W / 2.0
        s = self.screen_rect()
        half = s.center().x()
        if self.face > 0:
            want = -1 if cx < half - FACE_HYST else 1
        else:
            want = 1 if cx > half + FACE_HYST else -1
        if want == self.face:
            if instant:                    # start-up: no visible turn on first show
                self._face_from = float(want)
                self._face_mix = float(want)
                self._face_t0 = -1.0
            return
        self.face = want
        if instant:
            self._face_from = float(want)
            self._face_mix = float(want)
            self._face_t0 = -1.0
        else:
            # start the pivot from wherever the previous one ended up, so a fast
            # back-and-forth drag does not snap
            self._face_from = self._face_mix
            self._face_t0 = time.perf_counter()

    def face_mix(self, now):
        """Eased +1..-1 scale factor for the current turn.

        Driven by the wall clock rather than by the 30 fps logic tick, so the
        pivot stays smooth on the 60 fps repaint. The width is clamped just above
        zero, which reads as her turning side-on instead of vanishing for a frame.
        """
        if self._face_t0 < 0.0:
            self._face_mix = float(self.face)
            return self._face_mix
        k = (now - self._face_t0) / FACE_TURN_SECS
        if k >= 1.0:
            self._face_mix = float(self.face)
            self._face_t0 = -1.0
            return self._face_mix
        e = k * k * (3.0 - 2.0 * k)                       # smoothstep
        m = self._face_from + (self.face - self._face_from) * e
        if abs(m) < FACE_MIN_MIX:
            m = FACE_MIN_MIX if self.face > 0 else -FACE_MIN_MIX
        self._face_mix = m
        return m

    def moveEvent(self, e):
        super().moveEvent(e)
        if getattr(self, 'face', None) is not None:
            self.update_facing()

    # ---------------- frame helpers ----------------
    def key(self):
        return OUTFIT_PREFIX.get(self.outfit, '') + self.pose

    def peek_label(self):
        return OUTFIT_PREFIX.get(self.outfit, '') + 'peek'

    def can(self, what):
        """Does the current outfit have artwork for this idle action?"""
        o = self.outfit
        if what == 'sit':
            return (o, 'sit') in self.have_pose
        if what == 'walk':            # both gait frames, or it would limp
            return all((o, f) in self.body_cache for f in ACTION_FRAMES['walk'])
        if what in ACTION_FRAMES:
            return (o, ACTION_FRAMES[what][0]) in self.body_cache
        if what == 'peek':
            return any((self.peek_label(), e) in self.peek_cache
                       for e in ('left', 'right', 'bottom'))
        if what == 'grab':
            return o in self.grab_cache
        return False

    def lines(self):
        if self.outfit == 'maid':
            return MAID_LINES
        if self.outfit == 'stage':
            return STAGE_LINES
        return LINES

    @staticmethod
    def _fit(pm):
        """Scale by the shared factor, whatever the source canvas is (bass frames are
        padded wider so the instrument is never chopped off)."""
        return pm.scaled(max(1, int(round(pm.width() * SCALE))),
                         max(1, int(round(pm.height() * SCALE))),
                         Qt.IgnoreAspectRatio, Qt.SmoothTransformation)

    def scaled(self, key, name):
        k = (key, name)
        if k not in self.pix:                 # e.g. micro-expr on a sit pose
            k = (key, 'normal')
        if k not in self.scaled_cache:
            pm = self._fit(self.pix[k])
            self.scaled_cache[k] = pm
            self.shadow_cache[k] = self._make_shadow(pm)
        return self.scaled_cache[k], self.shadow_cache[k]

    @staticmethod
    def _alpha_height(pm):
        """Height of the opaque part of a pixmap, in pixels (0 if fully clear)."""
        img = pm.toImage().convertToFormat(QImage.Format_ARGB32)
        w, h = img.width(), img.height()
        if not w or not h:
            return 0
        ptr = img.bits()
        ptr.setsize(img.byteCount())
        a = np.frombuffer(ptr, np.uint8).reshape(h, img.bytesPerLine() // 4, 4)[:, :w, 3]
        rows = np.where((a > 24).any(axis=1))[0]
        return int(rows[-1] - rows[0] + 1) if len(rows) else 0

    @staticmethod
    def _make_shadow(pm):
        sh = QPixmap(pm.size())
        sh.fill(QColor(0, 0, 0, 0))
        sp = QPainter(sh)
        sp.setCompositionMode(QPainter.CompositionMode_SourceIn)
        sp.fillRect(sh.rect(), QColor(28, 30, 42, 85))
        sp.end()
        return sh

    def _build_peek(self, label, pk, outfit=None):
        """Use the SAME scale as normal standing frames (640x960 -> CHAR_W x CHAR_H),
        then hide everything below the fists. The docked head is therefore exactly the
        same size / position as the un-docked pet — no zoom, for any outfit.
        Side frames are rotated back to the sideways (non-front-face) peek.
        """
        # same scale as standing frames, then corrected so the head width matches exactly
        prm = self.peek_params.get(label, {})
        fs = prm.get('head_scale', PEEK_HEAD_SCALE.get(label, 1.0))
        fist_f = prm.get('fist_f', PEEK_FIST_F.get(label, 0.80))
        fw, fh = max(1, int(round(CHAR_W * fs))), max(1, int(round(CHAR_H * fs)))
        frame = pk.scaled(fw, fh, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        img = frame.toImage()
        fist_y = int(fh * (fist_f + PEEK_CUT_PAD_F))
        for y in range(fist_y, img.height()):          # drop body below the fists
            for x in range(img.width()):
                if img.pixelColor(x, y).alpha():
                    c = img.pixelColor(x, y)
                    c.setAlpha(0)
                    img.setPixelColor(x, y, c)
        reveal = QPixmap.fromImage(img)

        panel = QPixmap(WIN_W, CHAR_H)
        panel.fill(QColor(0, 0, 0, 0))
        q = QPainter(panel)
        # horizontally centered at y=0 so the fist line stays at fist_y (dock math uses it)
        q.drawPixmap((WIN_W - fw) // 2, 0, reveal)
        q.end()

        # clockwise -> fists on the left edge; counter-clockwise -> fists on the right
        variants = {
            'bottom': panel,
            'left': panel.transformed(QTransform().rotate(90), Qt.SmoothTransformation),
            'right': panel.transformed(QTransform().rotate(-90), Qt.SmoothTransformation),
        }
        for edge, pm in variants.items():
            self.peek_cache[(label, edge)] = (pm, self._make_shadow(pm))
            self.peek_bbox[(label, edge)] = self._content_bbox(pm)

    @staticmethod
    def _content_bbox(pm):
        """Tight bounding box of non-transparent pixels in a pixmap."""
        img = pm.toImage()
        minx, miny, maxx, maxy = img.width(), img.height(), -1, -1
        for y in range(img.height()):
            for x in range(img.width()):
                if img.pixelColor(x, y).alpha() > 24:
                    if x < minx:
                        minx = x
                    if x > maxx:
                        maxx = x
                    if y < miny:
                        miny = y
                    if y > maxy:
                        maxy = y
        if maxx < 0:
            return (0, pm.width() - 1, 0, pm.height() - 1)
        return (minx, maxx, miny, maxy)

    def body(self, name):
        """Whole-body frame: 'front' = current normal frame, others from body_cache."""
        if name == 'front':
            return self.scaled(self.key(), 'normal')
        return self.body_cache.get((self.outfit, name), self.scaled(self.key(), 'normal'))

    def _mix(self, pa, pb, w):
        """Cross-fade two frames into ONE opaque bitmap, pixel by pixel.
        叠加式混合不够用：pb 透明的地方（被咬短的那截草、消失掉的问号）会
        原样露出 pa，两张图其实从没换过位置。所以这里按预乘 alpha 做线性插值，
        "少掉的那一块"才会真的少掉。"""
        w = 0.0 if w < 0.0 else (1.0 if w > 1.0 else w)
        wq = round(w * 50.0) / 50.0
        ck = (pa.cacheKey(), pb.cacheKey(), wq)
        hit = self.mix_cache.get(ck)
        if hit is not None:
            return hit
        out_pm = QPixmap(pa.size())
        out_pm.fill(QColor(0, 0, 0, 0))
        ia = pa.toImage().convertToFormat(QImage.Format_RGBA8888)
        ib = pb.toImage().convertToFormat(QImage.Format_RGBA8888)
        if ia.size() != ib.size():
            ia = ia.scaled(ib.size())
        W, H = ib.width(), ib.height()
        ba, bb = ia.constBits(), ib.constBits()
        ba.setsize(ia.byteCount())
        bb.setsize(ib.byteCount())
        aa = np.frombuffer(ba, np.uint8).reshape(H, ia.bytesPerLine() // 4, 4)[:, :W, :]
        cb = np.frombuffer(bb, np.uint8).reshape(H, ib.bytesPerLine() // 4, 4)[:, :W, :]
        # 预乘空间里插值：两帧的眼睛高光位置不同，直接按颜色插值会在过渡中间
        # 把两块白相加成一片白光，只有预乘之后带权相加才是对的
        a_a = aa[..., 3:4].astype(np.float32) / 255.0
        b_a = cb[..., 3:4].astype(np.float32) / 255.0
        a_pm = aa[..., :3].astype(np.float32) * a_a
        b_pm = cb[..., :3].astype(np.float32) * b_a
        o_pm = a_pm * (1.0 - wq) + b_pm * wq
        o_a = a_a * (1.0 - wq) + b_a * wq
        safe = np.maximum(o_a, 1e-6)
        rgb = np.where(o_a > 1e-6, o_pm / safe, 0.0)
        outv = np.concatenate([np.clip(rgb, 0, 255), np.clip(o_a * 255.0, 0, 255)], axis=2)
        outv = np.ascontiguousarray(outv.astype(np.uint8))
        img = QImage(outv.data, W, H, W * 4, QImage.Format_RGBA8888).copy()
        out_pm = QPixmap.fromImage(img)
        val = (out_pm, self._make_shadow(out_pm))
        if len(self.mix_cache) > 130:
            self.mix_cache.clear()
        self.mix_cache[ck] = val
        return val

    def display_frames(self):
        """Return list of (scaled_pixmap, shadow, opacity) to draw this frame."""
        key = self.key()
        if self.grabbing and self.can('grab'):
            pm, sh = self.grab_cache[self.outfit]
            return [(pm, sh, 1.0)]
        if self.action == 'walk':
            # the gait beat follows the step counter, not the wall clock, so the
            # foot always lands on the beat the body is sliding to
            nm = 'walk_%d' % WALK_SEQ[self.walk_frame % len(WALK_SEQ)]
            if (self.outfit, nm) in self.body_cache:
                pm, sh = self.body(nm)
                return [(pm, sh, 1.0)]
        frames = ACTION_FRAMES.get(self.action)
        if frames:
            # 只用这套服装真有的帧：女仆装原来只有一张贝斯图，缺帧时不是抖回站姿
            avail = [n for n in frames if (self.outfit, n) in self.body_cache]
            if avail:
                if len(avail) == 1:
                    pm, sh = self.body(avail[0])
                    return [(pm, sh, 1.0)]
                # 两帧之间不硬切：按一拍的正弦包络叠化，0→1→0，每拍结束都回到
                # 第一帧，所以既跟得上节奏，也不会出现"跳一下"的换图
                base = self.action_t0 or time.perf_counter()
                beat = PLAY_SWAP_SECS.get(self.action, 0.55)
                ph = ((time.perf_counter() - base) / beat) % 1.0
                if self.action in HARD_CUT_ACTIONS:
                    # 两帧差在"东西少了一块"上的动作（咬掉的草、低头）不能叠化：
                    # 中间态会同时看见两个头，直接按拍子硬切反而像逐帧动画
                    pm, sh = self.body(avail[1] if 0.5 <= ph < 1.0 else avail[0])
                    return [(pm, sh, 1.0)]
                w = 0.5 - 0.5 * math.cos(TAU * ph)
                pa, sa = self.body(avail[0])
                pb, sb = self.body(avail[1])
                pm, sh = self._mix(pa, pb, w)
                return [(pm, sh, 1.0)]
        if self.blink_active:
            if self.blink_i in (1, 2, 3) and self.expr not in ('normal', None):
                # 闭眼那三帧用当前表情的专属闭眼图，表情和嘴保持不动
                pm, sh = self.scaled(key, f'{self.expr}_blink')
            else:
                pm, sh = self.scaled(key, f'blink_{self.blink_i}')
            return [(pm, sh, 1.0)]
        if self.prev_expr and self.mix < 1.0:
            p1, s1 = self.scaled(key, self.prev_expr)
            p2, s2 = self.scaled(key, self.expr)
            pm, sh = self._mix(p1, p2, self.mix)
            return [(pm, sh, 1.0)]
        pm, sh = self.scaled(key, self.expr)
        return [(pm, sh, 1.0)]

    # ---------------- 动作过渡 ----------------
    def _snap_frames(self):
        """留住"此刻这一帧"，换姿势时让它以残影的形式淡出。"""
        try:
            return self.display_frames()
        except Exception:
            return None

    def _begin_fade(self):
        """开始一段过渡：旧姿势不动，只是从画面上慢慢让位。"""
        fr = self._snap_frames()
        if not fr:
            return
        self._fade_prev = fr
        self._fade_t0 = time.perf_counter()

    def fade_amount(self, now):
        """残影还剩多少（1 → 0），过渡结束后顺手把引用松开。"""
        if not self._fade_prev:
            return 0.0
        span = ACTION_FADE_IN
        k = (now - self._fade_t0) / span if span > 0 else 1.0
        if k >= 1.0:
            return 0.0
        if k <= 0.0:
            return 1.0
        return 1.0 - k

    def action_env(self, now):
        """(动作已跑的秒数, 形变包络 0..1)。

        包络在进出场两端都是 0：起手时形变从 0 长出来，结束前 0.45 秒又缩回 0，
        人物先回到中性姿势，再淡回站立帧——首尾帧因此完全一致。
        """
        if self.action is None or self.action == 'walk':
            return 0.0, 0.0
        if self.action_t0 <= 0.0:
            self.action_t0 = now
        ft = max(0.0, now - self.action_t0)
        e_in = min(1.0, ft / ACTION_FADE_IN)
        e_out = min(1.0, max(0.0, self.action_left / 30.0) / ACTION_SETTLE_SECS)
        env = min(e_in, e_out)
        return ft, env * env * (3.0 - 2.0 * env)      # smoothstep
    # ---------------- timers / animation ----------------
    def build_timers(self):
        self.tick = QTimer(self)
        self.tick.timeout.connect(self.animate)
        self.tick.start(33)
        # Logic stays at 30 fps (all the *_left counters assume that), but the
        # standing pose is repainted at 60 fps from a real-time phase so the ear
        # drift never steps a whole pixel at a time.
        self.motion_timer = QTimer(self)
        self.motion_timer.timeout.connect(self._motion_tick)
        self.motion_timer.start(MOTION_FPS_MS)
        self.blink_timer = QTimer(self)
        self.blink_timer.timeout.connect(self.trigger_blink)
        self.blink_timer.start(2400)
        self.idle_timer = QTimer(self)
        self.idle_timer.timeout.connect(self.maybe_idle_action)
        self.idle_timer.start(1000)
        self.reminder_timer = QTimer(self)
        self.reminder_timer.timeout.connect(self.reminder_tick)
        self.reminder_timer.start(1000)
        # Build the sway table in the background shortly after launch: two frames
        # per 16 ms tick stays inside the 60 fps budget, so the very first ear
        # flick never has to build frames mid-animation.
        self._warm_queue = None
        self._warm_timer = QTimer(self)
        self._warm_timer.timeout.connect(self._warm_tick)
        QTimer.singleShot(800, self._start_prewarm)

    def _start_prewarm(self):
        if self._warm_queue is not None:
            return
        self._warm_queue = list(range(-EAR_FRAME_N, EAR_FRAME_N + 1))
        self._warm_timer.start(16)

    def _warm_tick(self):
        pm, sh = self.scaled(self.key(), self.expr)
        for _ in range(2):
            if not self._warm_queue:
                self._warm_timer.stop()
                return
            self.sway_frame(pm, sh, self._warm_queue.pop() * EAR_FRAME_STEP)

    def trigger_blink(self):
        self.blink_timer.setInterval(random.randint(2400, 6200))
        if (not self.blink_active and not self.dragging and not self.grabbing
                and self.edge is None and self.action in (None, 'sit')):
            # 'sit' has its own blink frames, so it must keep blinking; the other
            # actions are single still frames and would blink with the wrong art
            self.blink_active = True
            self.blink_i = 0
            self.blink_tick = 0
            self._double_blink = random.random() < 0.16

    def set_expr(self, name, crossfade=True):
        if name == self.expr:
            return
        if crossfade and name in self.EXPRS.get(self.key(), ['normal']):
            self.prev_expr = self.expr
            self.mix = 0.0
        else:
            self.prev_expr = None
            self.mix = 1.0
        self.expr = name

    def animate(self):
        self.t += 0.05
        now = time.perf_counter()

        # cat ears: a spontaneous short flick on top of the slow hair drift.
        # Timestamps instead of frame counters, so the flick envelope stays
        # continuous even though this logic tick only runs at 30 fps.
        if (self.ear_twitch_at is not None
                and now - self.ear_twitch_at > EAR_TWITCH_SECS + 0.05):
            self.ear_twitch_at = None
        elif (self.ear_twitch_at is None and self.pose == 'stand'
              and not (self.dragging or self.grabbing or self.action is not None
                       or self.edge is not None)
              and now >= self.ear_twitch_next):
            self.ear_twitch_at = now
            self.ear_twitch_next = now + random.uniform(*EAR_TWITCH_GAP)

        # Keep the 60 fps repaint alive for the standing pose AND for any action:
        # the actions sway/tilt on a real-time phase, so a 33 ms repaint would step
        # them visibly. While docked / dragged / held the pose has its own motion.
        # 探头贴边也算"有自己的运动"：滑出、浮动、悬停星光都是按真实时间算的，
        # 33 ms 一帧会让滑出看着一格一格，所以它也要 60 fps。
        edge_peek_on = (self.edge in ('left', 'right')
                        and self.outfit in self.edge_peek)
        # 贴底（任务栏 / 窗口上下沿）平时是静态的，只有鼠标摸上来那一下要爆星 + 星星呼吸，
        # 才临时开 60 fps；没摸的时候让 30 fps 的逻辑帧去重画就够。
        dock_fx_on = (self.edge in ('bottom', 'wtop', 'wbot')
                      and (self.peek_label(), 'bottom') in self.peek_cache
                      and (self._bd_hover or self._bd_hv > 0.02))
        # 贴着的那个应用窗口正在被拖 / 正在缩放：跟随也要 60 fps，不然她是一格一格
        # 蹦过去的（30 fps 逻辑帧只负责算位置，画还是交给 60 fps）
        dock_move_on = (self.dock_win is not None
                        and (now - self._dw_moved_at) < 0.22)
        # 吸附在窗口边上时必须一直问窗口位置 —— 这条不能依赖 motion_timer 是否在跑
        self._follow_dock_win()
        want_motion = ((self.pose == 'stand' or self.action is not None
                        or edge_peek_on or dock_fx_on or dock_move_on)
                       and not (self.dragging or self.grabbing
                                or (self.edge is not None
                                    and not (edge_peek_on or dock_fx_on or dock_move_on))))
        if want_motion and not self.motion_timer.isActive():
            self.motion_timer.start(MOTION_FPS_MS)
        elif not want_motion and self.motion_timer.isActive():
            self.motion_timer.stop()

        if self.mix < 1.0:
            self.mix = min(1.0, self.mix + 0.11)
            if self.mix >= 1.0:
                self.prev_expr = None

        # low-frequency micro-expression switching; none while dragging/docked/grabbing
        self.expr_left -= 1
        if (self.expr_left <= 0 and not self.blink_active and self.action is None
                and not self.grabbing and self.edge is None and not self.dragging):
            # Draw only from expressions this outfit actually has artwork for.
            # Otherwise a missing frame silently renders as 'normal', which skews
            # the real distribution (and is why the stage outfit used to look
            # like it blushed much more often than the others).
            avail = set(self.EXPRS.get(self.key(), ['normal']))
            pool = [(nm, w * self.expr_mult(nm)) for nm, w in EXPR_WEIGHTS
                    if nm in avail]
            pool = [(nm, w) for nm, w in pool if w > 0.001]
            if not pool:
                pool = [('normal', 1)]      # 全调到 0 就退成一贯的平常脸
            # 倍率是小数，权重加起来也是小数，这里必须用浮点抽签——
            # 之前用 randint 会在调过表情频率后抛 TypeError，把整个进程带崩。
            total = float(sum(w for _, w in pool))
            r = random.uniform(0.0, total)
            acc = 0.0
            pick = pool[-1][0]
            for nm, w in pool:
                acc += w
                if r <= acc:
                    pick = nm
                    break
            self.set_expr(pick)
            self.expr_left = self._expr_gap(10, 20)

        if self.blink_active:
            self.blink_tick += 1
            if self.blink_tick >= BLINK_DELAY[min(self.blink_i, BLINK_N - 1)]:
                self.blink_tick = 0
                self.blink_i += 1
                if self.blink_i >= BLINK_N:
                    if getattr(self, '_double_blink', False) and random.random() < 0.7:
                        self._double_blink = False
                        self.blink_i = 0
                    else:
                        self._double_blink = False
                        self.blink_active = False

        # any running action counts down, then returns to the standing pose
        if self.action is not None:
            self.action_tick += 1
            self.action_left -= 1
            if self.action_left <= 0:
                # 走的最后一步：先留住动作的最后一帧，让它淡出，而不是硬切回站立
                self._begin_fade()
                self.action = None
                self.action_tick = 0
                self.action_t0 = 0.0
                self.pose = 'stand'
                self.set_expr('normal', crossfade=False)

        # lifted swing: damped spring, kicked by cursor movement + tiny struggles
        if self.grabbing:
            target = GRAB_BASE_ANG + self.grab_drive
            acc = -GRAB_STIFF * (self.grab_ang - target) - GRAB_DAMP * self.grab_vel
            self.grab_vel += acc * 0.033
            self.grab_ang += self.grab_vel * 0.033
            self.grab_ang = max(-GRAB_LIMIT, min(GRAB_LIMIT, self.grab_ang))
            self.grab_drive *= 0.90
            if random.random() < 0.05:                  # small squirming
                self.grab_vel += random.uniform(-8.0, 8.0)
        elif self.land_left > 0:
            self.land_left -= 1

        if self.bubble_left > 0:
            self.bubble_left -= 1
            if self.bubble_left < 25:
                self.bubble_alpha = max(0.0, self.bubble_left / 25.0)

        # gaze follows the cursor; eased so the glance never snaps or jitters
        if self.eyes and self.edge is None and not self.grabbing:
            gp = QCursor.pos()
            ec = self.mapToGlobal(QPoint(WIN_W // 2, CHAR_TOP + int(CHAR_H * 0.34)))
            vx = float(gp.x() - ec.x())
            vy = float(gp.y() - ec.y())
            d = math.hypot(vx, vy) or 1.0
            mag = min(1.0, d / 200.0)
            tx, ty = vx / d * mag, vy / d * mag
        else:
            tx = ty = 0.0
        self.eye_dx += (tx - self.eye_dx) * 0.16
        self.eye_dy += (ty - self.eye_dy) * 0.16

        if self.edge is not None:
            self._topmost_tick += 1
            if self._topmost_tick >= TOPMOST_REASSERT_TICKS:
                self._topmost_tick = 0
                self._set_win_topmost(True)

        # 探头贴边的空档：隔几秒缩回屏后躲一下，再自己探出来，别一直定格。
        # 只在"没被摸到"的时候躲；手在上面时就把下一次往后推。
        if edge_peek_on:
            if self._pk_duck_until > 0.0 and now >= self._pk_duck_until:
                self._pk_duck_until = 0.0
                self._pk_duck_at = now + random.uniform(*EDGE_DUCK_GAP)
            elif self._pk_hover:
                self._pk_duck_at = max(self._pk_duck_at, now + 0.8)
            elif self._pk_duck_until <= 0.0 and now >= self._pk_duck_at:
                self._pk_duck_until = now + random.uniform(*EDGE_DUCK_STAY)
                self.raise_()

        self.update()

    # ---------------- 活跃度 ----------------
    def act_mult(self, name):
        """某个动作的随机权重倍率，0 表示不自动出现。"""
        try:
            return max(0.0, float((self.cfg.get('act') or {}).get(name, 1.0)))
        except (TypeError, ValueError):
            return 1.0

    def expr_mult(self, name):
        try:
            return max(0.0, float((self.cfg.get('expr') or {}).get(name, 1.0)))
        except (TypeError, ValueError):
            return 1.0

    def _act_rate(self):
        """所有动作倍率的均值：一起调高，整体也就更勤快。"""
        vals = [self.act_mult(nm) for nm, _w in IDLE_ACTION_WEIGHTS if self.can(nm)]
        return (sum(vals) / len(vals)) if vals else 0.0

    def _expr_rate(self):
        vals = [self.expr_mult(nm) for nm, _w in EXPR_WEIGHTS]
        return (sum(vals) / len(vals)) if vals else 0.0

    def _expr_gap(self, lo=10, hi=18):
        """隔多少个逻辑帧（30/s）换一次微表情；倍率越高间隔越短。"""
        m = max(0.02, self._expr_rate())
        return max(60, int(random.uniform(lo, hi) * 30 / m))

    def _idle_gap(self):
        return int(random.uniform(*IDLE_GAP_SECONDS))

    def set_mult(self, kind, key, value):
        """外观设置里拧了一格：值落在 0~3，存盘，立刻生效。"""
        v = round(max(MULT_MIN, min(MULT_MAX, float(value))) / MULT_STEP) * MULT_STEP
        d = self.cfg.setdefault(kind, {})
        d[key] = round(v, 2)
        self.save_cfg()

    def maybe_idle_action(self):
        if (self.stand_hold > 0 or self.action is not None or self.dragging
                or self.grabbing or self.edge is not None):
            return
        if self.idle_gap > 0:              # rest a little between two poses
            self.idle_gap -= 1
            return
        if random.random() >= IDLE_ACTION_RATE * self._act_rate():
            return
        pool = [(nm, w * self.act_mult(nm)) for nm, w in IDLE_ACTION_WEIGHTS
                if self.can(nm)]
        pool = [(nm, w) for nm, w in pool if w > 0.001]
        if len(pool) > 1:                  # never the same pose twice in a row
            pool = [(nm, w) for nm, w in pool if nm != self.last_idle] or pool
        if not pool:
            return
        r = random.uniform(0.0, float(sum(w for _, w in pool)))
        acc = 0.0
        pick = pool[-1][0]
        for nm, w in pool:
            acc += w
            if r <= acc:
                pick = nm
                break
        self.last_idle = pick
        self.start_action(pick, quiet=True)

    # ---------------- walking ----------------
    def begin_walk(self, quiet=False):
        """Pick a random direction + step count and walk to a new spot.

        Distance comes from the step count, so she stops somewhere different every
        time. The target is clamped inside the usable screen: near an edge she
        simply takes a shorter walk instead of pushing herself half off the desktop.
        """
        if (self.dragging or self.grabbing or self.edge is not None
                or not self.can('walk')):
            return False
        scr = self.screen_rect()
        lo = scr.left() + WALK_EDGE_PAD
        hi = scr.right() - WIN_W - WALK_EDGE_PAD
        if hi <= lo:
            return False
        x = self.x()
        room_r = hi - x
        room_l = x - lo
        steps = random.randint(*WALK_STEPS)
        dist = steps * WALK_STEP_PX
        order = [1, -1]
        random.shuffle(order)
        pick = None
        for d in order:                     # prefer a side with room for the whole walk
            if (room_r if d > 0 else room_l) >= dist * 0.6:
                pick = d
                break
        if pick is None:
            pick = 1 if room_r >= room_l else -1
        room = room_r if pick > 0 else room_l
        dist = min(dist, room)
        if dist < WALK_STEP_PX * 1.5:       # already jammed against the edge
            return False
        steps = max(2, int(round(dist / WALK_STEP_PX)))

        self.blink_active = False
        self.prev_expr = None
        self.mix = 1.0
        self.expr = 'normal'
        self.pose = 'stand'
        self._begin_fade()                  # 站起来的那一下也是过渡，不是跳切
        self.action = 'walk'
        self.action_tick = 0
        self.action_left = 30 * 90          # safety cap; distance ends the walk
        self.action_t0 = 0.0
        self.walk_dir = pick
        self.walk_left = float(dist)
        self.walk_pos = float(x)
        self.walk_steps_left = steps
        self.walk_frame = 0
        self.walk_step_left = WALK_BEAT_SECS
        self.walk_settle = 0.0
        self.walk_last = time.perf_counter()
        # face the way she travels: walking right = mirrored (face -1),
        # walking left = as drawn (face +1). A full pivot, not a one-frame pop.
        want = -1 if pick > 0 else 1
        if want != self.face:
            self._face_from = float(self._face_mix)
            self.face = want
            self._face_t0 = time.perf_counter()
        self.idle_gap = self._idle_gap()
        if not quiet:
            line = ACTION_LINES.get('walk')
            if line:
                self.say(line, frames=100)
        return True

    def _motion_tick(self):
        """60 fps clock: advance the walk (if any), then repaint."""
        if self.action == 'walk':
            self._walk_advance()
        self._follow_dock_win()        # 窗口正被拖着时靠这 60 fps 帧跟得更紧
        self.update()

    def _walk_advance(self):
        now = time.perf_counter()
        dt = now - self.walk_last
        self.walk_last = now
        if dt <= 0.0:
            return
        dt = min(dt, 0.06)                  # a stalled tick must never teleport her

        if self.walk_settle > 0.0:          # arrived: hold the pose for a beat
            self.walk_settle -= dt
            if self.walk_settle <= 0.0:
                self._end_walk()
            return

        self.walk_step_left -= dt
        if self.walk_step_left <= 0.0:
            self.walk_step_left += WALK_BEAT_SECS
            self.walk_frame = (self.walk_frame + 1) % len(WALK_SEQ)
            self.walk_steps_left -= 1   # one beat = one whole step

        ease = 1.0                          # slow down over the last step
        if self.walk_left < WALK_STEP_PX:
            ease = 0.45 + 0.55 * max(0.0, self.walk_left / WALK_STEP_PX)
        step = min(self.walk_left, WALK_SPEED * ease * dt)
        self.walk_left -= step
        self.walk_pos += self.walk_dir * step
        nx = int(round(self.walk_pos))
        if nx != self.x():
            self.move(nx, self.y())
        if self.walk_left <= 0.5:
            self.walk_left = 0.0
            self.walk_settle = WALK_SETTLE_SECS

    def _end_walk(self):
        self._begin_fade()                  # 停下时把最后一步留成残影
        self.action = None
        self.action_tick = 0
        self.action_left = 0
        self.action_t0 = 0.0
        self.pose = 'stand'
        self.walk_left = 0.0
        self.walk_steps_left = 0
        self.walk_settle = 0.0
        self.set_expr('normal', crossfade=False)
        self.cfg['x'], self.cfg['y'] = self.x(), self.y()
        self.save_cfg()
        self.update_facing()                # hand the pose back to the half-screen rule
        self.maybe_dock()                   # 自己走到窗口边上也照样吸上去

    def start_action(self, name, frames=None, quiet=False):
        """Run one 动作 entry for a while, then stand back up.

        'stand' is not an action: it simply cancels everything (and holds the
        standing pose for a while so a random idle does not fire right after).
        """
        if name == 'stand':
            self.stand_up()
            return
        if name == 'walk':
            self.begin_walk(quiet=quiet)
            return
        if self.dragging or self.grabbing or self.edge is not None:
            return
        if not self.can(name):
            return
        # 起手：站位（或上一个动作）的最后一帧留成残影，新姿势从里面长出来
        self._begin_fade()
        self.blink_active = False
        self.prev_expr = None
        self.mix = 1.0
        self.expr = 'normal'
        self.pose = 'sit' if name == 'sit' else 'stand'
        self.action = name
        self.action_t0 = time.perf_counter()
        self.action_tick = 0
        lo, hi = ACTION_SECONDS.get(name, (8, 14))
        self.action_left = frames or int(random.uniform(lo, hi) * 30)
        self.idle_gap = self._idle_gap()
        if not quiet:
            line = ACTION_LINES.get(name)
            if line:
                self.say(line, frames=110)

    def stop_actions(self):
        """End whatever action is running and go back to standing."""
        if self.action is not None:
            self._begin_fade()              # 收起动作也走淡出，不做硬切
        self.action = None
        self.action_tick = 0
        self.action_t0 = 0.0
        self.action_left = 0
        self.pose = 'stand'
        self.walk_left = 0.0
        self.walk_steps_left = 0
        self.walk_settle = 0.0

    def say(self, text, frames=130):
        self.bubble_text = text
        self.bubble_left = frames
        self.bubble_alpha = 1.0

    def broke_alert(self, why=''):
        """对话模型的余额用完了。别装作没事，摆出讨饭的姿势把话说清楚；
        十分钟内只闹一次，免得每说一句都举碗。"""
        now = time.time()
        if now - getattr(self, '_broke_at', 0.0) < 600.0:
            return False
        self._broke_at = now
        if self.pose != 'sit':
            self.start_action('beg')
        self.say('……要吃草了。', 220)
        return True

    # ---------------- health reminders & memo ----------------
    def build_reminders(self):
        """Restore across restarts. A stale due time (machine was off for hours) is
        pushed forward instead of firing a pile of overdue bubbles at once."""
        now = time.time()
        for kind in REMINDER_KINDS:
            allowed = REMINDER_MINUTES[kind]
            on = bool(self.cfg.get(kind + '_on', REMINDER_DEFAULTS[kind][0]))
            mins = int(self.cfg.get(kind + '_min', REMINDER_DEFAULTS[kind][1]))
            if mins not in allowed:
                mins = REMINDER_DEFAULTS[kind][1]
            nxt = float(self.cfg.get(kind + '_next', 0) or 0)
            if not on or nxt <= 0 or nxt < now - 60 or nxt > now + mins * 60 + 60:
                nxt = now + mins * 60
            self.cfg[kind + '_on'] = on
            self.cfg[kind + '_min'] = mins
            self.cfg[kind + '_next'] = nxt
        # 任务列表：先把旧版那条单独的定时提醒搬进来，再校准关机期间错过的提醒
        self._migrate_legacy_timer()
        self.tasks.normalise(now)
        self.tasks.save()
        self.save_cfg()

    def _migrate_legacy_timer(self):
        """旧版本只存一条定时提醒（cfg 里的 timer_*）。只搬一次，然后删掉旧字段。"""
        if self.cfg.get('timers_migrated'):
            return
        self.cfg['timers_migrated'] = True
        due = float(self.cfg.get('timer_due', 0) or 0)
        if self.cfg.get('timer_on') and due > 0:
            self.tasks.add_timer(self.cfg.get('timer_label') or '时间到了', due,
                                 bool(self.cfg.get('timer_repeat')))
        for k in LEGACY_TIMER_KEYS:
            self.cfg.pop(k, None)

    def _reset_reminder(self, kind, now=None):
        mins = int(self.cfg.get(kind + '_min', REMINDER_DEFAULTS[kind][1]))
        self.cfg[kind + '_next'] = (now if now is not None else time.time()) + mins * 60
        self.save_cfg()

    def reminder_tick(self):
        if self.stand_hold > 0:
            self.stand_hold -= 1
        now = time.time()
        # 任务列表里的定时提醒优先。同一秒有几条一起到点，只弹第一条，其余
        # 顺延一分钟；周期提醒撞在一起时同样往后推，绝不叠一摞卡片。
        dues = self.tasks.due_timers(now)
        if dues:
            first = dues[0]
            for other in dues[1:]:
                other['due'] = now + 60
            self.tasks.advance(first['id'], now)
            for kind in REMINDER_KINDS:
                if (self.cfg.get(kind + '_on') and
                        float(self.cfg.get(kind + '_next', 0) or 0) <= now):
                    self.cfg[kind + '_next'] = now + 60
            self.save_cfg()
            self.fire_custom_reminder(first)
            return
        due = None
        for kind in REMINDER_KINDS:
            if not self.cfg.get(kind + '_on'):
                continue
            nxt = float(self.cfg.get(kind + '_next', 0) or 0)
            if nxt <= 0:
                self._reset_reminder(kind, now)
            elif now >= nxt:
                if due is None:
                    due = kind
                    self._reset_reminder(kind, now)
                else:
                    # two reminders landing together: stagger the second by a minute
                    self.cfg[kind + '_next'] = now + 60
                    self.save_cfg()
        if due:
            self.fire_reminder(due)

    def fire_reminder(self, kind):
        if kind == 'memo' and not self.tasks.memo_pending():
            # 备忘录里的待办全勾掉了：这条提醒就不用再响了
            if self.isVisible():
                self.say("……备忘录里的事，都做完了。", frames=150)
            return
        text = random.choice(REMINDER_LINES[kind])
        if self.isVisible():
            self.say(text, frames=230)
        self.notify("猫耳山田凉桌宠", text)
        # Optional delivery: a real dialog card, in addition to the quiet bubble
        # and the glass toast. Switch it off in 提醒设置 for bubble-only mode.
        if self.cfg.get('popup_on'):
            self.show_reminder_dialog(kind, text)

    # ---- custom countdown / clock timer ----
    @staticmethod
    def _fmt_dur(sec):
        sec = max(0, int(sec))
        if sec >= 3600:
            return "%d小时%d分" % (sec // 3600, (sec % 3600) // 60)
        return "%d:%02d" % (sec // 60, sec % 60)

    def _ask(self, title, prompt, default=''):
        try:
            return ui.ask_text(title, prompt, default)
        except Exception:
            return None

    def start_datetime(self, y, mo, d, hh, mm, label='', repeat=False):
        """新增一条绝对时间点的提醒，进任务列表；也可设为每天同一时刻。"""
        hh, mm = int(hh), int(mm)
        now = time.time()
        if repeat:
            n = time.localtime()
            due = time.mktime((n.tm_year, n.tm_mon, n.tm_mday,
                               hh, mm, 0, 0, 0, -1))
            if due <= now:
                due += 86400
        else:
            due = time.mktime((int(y), int(mo), int(d),
                               hh, mm, 0, 0, 0, -1))
            if due <= now:
                # 日期已经过去：滚到最近的未来同一时刻，而不是死板地加一天
                n = time.localtime()
                due = time.mktime((n.tm_year, n.tm_mon, n.tm_mday,
                                   hh, mm, 0, 0, 0, -1))
                if due <= now:
                    due += 86400
        self.tasks.add_timer(label, due, repeat)
        self.on_tasks_changed(None)
        n = len(self.tasks.pending_timers())
        self.say("……%s，记下了。" % time.strftime('%m月%d日 %H:%M',
                                                  time.localtime(due)) +
                 ("（每天）" if repeat else "") +
                 ("，列表里一共 %d 条定时。" % n if n > 1 else ""), frames=120)

    def open_schedule(self):
        old = getattr(self, 'schedule', None)
        if old is not None:
            try:
                old.close()
            except Exception:
                pass
        w = ScheduleSheet(self)
        self.schedule = w
        w.center_on(dy=-20)
        w.show()
        w.raise_()
        w.activateWindow()

    def preview_schedule(self, text=''):
        """预览定时提醒弹窗，不影响已经设好的任务。"""
        nxt = self.tasks.next_timer()
        t = (text or (nxt['text'] if nxt else '') or '').strip() or REMINDER_TIPS['timer']
        self.show_reminder_dialog('timer', t)

    def preview_bubble(self):
        """预览安静模式：台词气泡 + 玻璃通知，不弹卡片。"""
        text = random.choice(WATER_LINES)
        if self.isVisible():
            self.say(text, frames=170)
        self.notify("猫耳山田凉桌宠", text)

    def cancel_timer(self):
        """撤掉最近的一条定时提醒（任务列表里也可以逐条删）。"""
        nxt = self.tasks.next_timer()
        if nxt is None:
            self.say("……没有要取消的定时。", frames=90)
            return
        self.tasks.remove_timer(nxt['id'])
        self.on_tasks_changed(None)
        self.say("……好，最近那条定时取消了。", frames=100)

    def fire_custom_reminder(self, task=None):
        text = (((task or {}).get('text') or '').strip()
                or "……时间到了，别忘了你说过的事。")
        if self.isVisible():
            self.say(text, frames=230)
        self.notify("定时提醒", text)
        if self.cfg.get('popup_on'):
            self.show_reminder_dialog('timer', text, tid=(task or {}).get('id'))
        self.on_tasks_changed(None)

    def show_reminder_dialog(self, kind, text, tid=None):
        """Only one popup at a time: a fresh reminder supersedes an unread card
        so the desktop never accumulates stale dialogs."""
        try:
            old = self.reminder_dialog
            if old is not None:
                old.close()
            d = ReminderDialog(self, kind, text,
                               bool(self.cfg.get('ontop', True)), tid=tid)
            self.reminder_dialog = d
            d.show()
            d.raise_()
            d.activateWindow()
        except Exception:
            self.reminder_dialog = None

    def snooze_reminder(self, kind, tid=None):
        if kind == 'timer' and tid:
            self.tasks.snooze(tid, SNOOZE_MINUTES * 60)
            self.on_tasks_changed(None)
        elif kind == 'timer':
            due = time.time() + SNOOZE_MINUTES * 60
            self.tasks.add_timer("……再提醒一次。", due, False)
            self.on_tasks_changed(None)
        else:
            self.cfg[kind + '_next'] = time.time() + SNOOZE_MINUTES * 60
            self.save_cfg()
        self.say("……好，%d 分钟后再叫你。" % SNOOZE_MINUTES, frames=90)

    def toggle_popup(self):
        self.set_popup_mode(not bool(self.cfg.get('popup_on')))

    def set_popup_mode(self, on):
        """Delivery format: True -> dialog card, False -> quiet bubble + tray."""
        on = bool(on)
        if bool(self.cfg.get('popup_on')) == on:
            return
        self.cfg['popup_on'] = on
        self.save_cfg()
        if not on and self.reminder_dialog is not None:
            self.reminder_dialog.close()
        self.say("……弹窗提醒，" + ("开着。" if on else "关了，用气泡和托盘就好。"),
                 frames=100)

    def card_portrait(self, kind):
        """Action portrait for a reminder card, matching the current outfit.

        Falls back to the school uniform shot (and finally the standing sprite)
        so a missing asset can never leave the card with an empty image slot.
        """
        pre = CARD_ART.get(kind, 'card_stand')
        for name in ('%s_%s.png' % (pre, self.outfit),
                     '%s_school.png' % pre,
                     CARD_ART_FALLBACK,
                     'stand_normal.png'):
            path = res_path(name)
            if os.path.exists(path):
                return path
        return res_path('stand_normal.png')

    def preview_popup(self):
        self.show_reminder_dialog('water', random.choice(WATER_LINES))

    def test_timer(self):
        """Preview the timer card without disturbing a running reminder."""
        nxt = self.tasks.next_timer()
        text = ((nxt['text'] if nxt else '') or '').strip() or \
            "……时间到了，别忘了你说过的事。"
        self.say(text, frames=150)
        self.show_reminder_dialog('timer', text)

    def toggle_memo_remind(self):
        on = not bool(self.cfg.get('memo_on'))
        self.cfg['memo_on'] = on
        self._reset_reminder('memo')
        self.say(("……备忘录，每 %d 分钟提醒一次。" % int(self.cfg['memo_min']))
                 if on else "……好，备忘录不提醒了。", frames=110)
        return on

    def memo_text(self):
        """Prefer the live editor when the memo window is open, else the file."""
        if self.memo is not None and self.memo.isVisible():
            return self.memo.edit.toPlainText()
        try:
            with open(MEMO_PATH, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception:
            return ""

    def write_memo(self, text):
        """任务列表勾掉/删掉某一条之后回写：先落盘，再同步已经打开的编辑框。"""
        try:
            tmp = MEMO_PATH + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                f.write(text)
            os.replace(tmp, MEMO_PATH)
        except Exception:
            pass
        if self.memo is not None:
            self.memo.set_text(text)

    def on_tasks_changed(self, why=None):
        """任务列表变了：两个面板跟着重排，桌宠偶尔回一句话。"""
        if self.tasklist is not None and self.tasklist.isVisible():
            self.tasklist.refresh()
        if self.settings is not None and self.settings.isVisible():
            self.settings._refresh_labels()
        if why == 'done' and self.isVisible():
            self.say("……嗯，这件事算完了。", frames=80)
        elif why == 'delete' and self.isVisible():
            self.say("……那就划掉了。", frames=80)

    def _sync_memo_button(self):
        if self.memo is not None:
            self.memo.set_remind_state(bool(self.cfg.get('memo_on')))

    def toggle_reminder(self, kind):
        on = not bool(self.cfg.get(kind + '_on'))
        self.cfg[kind + '_on'] = on
        self._reset_reminder(kind)
        self._sync_memo_button()
        self.say("……好，我会记得提醒你。" if on else "嗯，那就不打扰了。", frames=90)

    def set_reminder_minutes(self, kind, mins):
        self.cfg[kind + '_min'] = int(mins)
        self._reset_reminder(kind)
        self.say("……每隔 %d 分钟，记住了。" % mins, frames=90)

    def test_reminder(self, kind):
        self._reset_reminder(kind)
        self.fire_reminder(kind)

    @staticmethod
    def _fmt_left(sec):
        sec = max(0, int(sec))
        return "%d:%02d" % (sec // 60, sec % 60)

    def reminder_status(self, kind):
        if not self.cfg.get(kind + '_on'):
            return "　%s（已关闭）" % REMINDER_NAMES[kind]
        mins = int(self.cfg.get(kind + '_min'))
        left = float(self.cfg.get(kind + '_next', 0) or 0) - time.time()
        return "✓ %s · 每%d分 · 剩%s" % (
            REMINDER_NAMES[kind], mins, self._fmt_left(left))

    def place_panel(self, w):
        """把面板放在桌宠旁边：优先左侧，放不下改右侧，再不行居中。
        只自动摆一次，之后用户拖到哪儿就留在哪儿。"""
        if getattr(w, '_placed', False):
            return
        scr = QApplication.screenAt(self.frameGeometry().center()) or QApplication.primaryScreen()
        av = scr.availableGeometry()
        gap = 16
        x = self.x() - w.width() - gap
        if x < av.left() + 8:
            x = self.x() + self.width() + gap
        if x + w.width() > av.right() - 8:
            x = av.center().x() - w.width() // 2
        x = max(av.left() + 8, min(x, av.right() - w.width() - 8))
        y = self.y() + self.height() - w.height()
        y = max(av.top() + 8, min(y, av.bottom() - w.height() - 8))
        w.move(x, y)
        w._placed = True

    def open_memo(self):
        if self.memo is None:
            self.memo = MemoWindow(bool(self.cfg.get('ontop', True)),
                                   on_remind=self.toggle_memo_remind,
                                   memo_on=bool(self.cfg.get('memo_on')))
        w = self.memo
        if not w.isVisible():
            self.place_panel(w)
        self._sync_memo_button()
        if w.isHidden():
            w.show()
        if w.isMinimized():
            w.setWindowState(w.windowState() & ~Qt.WindowMinimized)
        w.raise_()
        w.activateWindow()

    def open_reminder_settings(self):
        if self.settings is None:
            self.settings = ReminderSettings(self, bool(self.cfg.get('ontop', True)))
        w = self.settings
        if w.isHidden():
            self.place_panel(w)
            w.show()
        if w.isMinimized():
            w.setWindowState(w.windowState() & ~Qt.WindowMinimized)
        w.refresh()
        w.raise_()
        w.activateWindow()

    def open_look_panel(self):
        if self.look is None:
            self.look = LookPanel(self, bool(self.cfg.get('ontop', True)))
        w = self.look
        if w.isHidden():
            self.place_panel(w)
            w.show()
        w.refresh()
        w.raise_()
        w.activateWindow()

    def open_model_panel(self):
        if getattr(self, 'model_panel', None) is None:
            self.model_panel = ModelPanel(self, bool(self.cfg.get('ontop', True)))
        w = self.model_panel
        if w.isHidden():
            self.place_panel(w)
            w.show()
        w.refresh()
        w.raise_()
        w.activateWindow()

    def restart_pet(self):
        """大小是模块级常量，改完只能重启进程，新尺寸才干净。"""
        self.save_cfg()
        try:
            script = os.path.abspath(sys.argv[0])
            QProcess.startDetached(sys.executable, [script] + sys.argv[1:],
                                   os.path.dirname(script))
        except Exception:
            pass
        self.hide()
        QTimer.singleShot(160, QApplication.quit)

    def open_tasklist(self):
        if self.tasklist is None:
            self.tasklist = TaskListWindow(self, bool(self.cfg.get('ontop', True)))
        w = self.tasklist
        if w.isHidden():
            self.place_panel(w)
            w.show()
        if w.isMinimized():
            w.setWindowState(w.windowState() & ~Qt.WindowMinimized)
        w.refresh()
        w.raise_()
        w.activateWindow()

    def stand_up(self):
        """Manual pose reset: stand still for a while instead of dropping into a
        random sit / bass-practice idle right afterwards."""
        self.undock()
        self.grabbing = False
        self.stop_actions()
        self.action = None
        self.pose = 'stand'
        self.prev_expr = None
        self.mix = 1.0
        self.expr = 'normal'
        self.stand_hold = STAND_HOLD_SECONDS
        self.say("……嗯，站好了。", frames=90)

    # ---------------- grab / dock ----------------
    def _start_grab(self):
        if self.dragging and not self.edge and self.can('grab'):
            self.grabbing = True
            self.blink_active = False
            self.grab_ang = 0.0
            self.grab_vel = GRAB_KICK       # the little jolt of being yanked up
            self.grab_drive = 0.0
            self._last_mx = None
            self.update()

    def _win_scale(self):
        """自己窗口的 DWM 可见框 / Win32 框 = 物理像素与本程序坐标的比值。

        关掉缩放感知的系统上这个值就是 1.0；125% 缩放的机器上大约是 1.25，
        别的窗口报的 DWM 框也按这个比值折回本程序坐标，贴边才对得齐。
        """
        sc = getattr(self, '_wsc', None)
        if sc is not None:
            return sc
        sc = 1.0
        try:
            h = ctypes.c_void_p(int(self.winId()))
            out = (ctypes.c_long * 4)()
            fr = (ctypes.c_long * 4)()
            if (ctypes.windll.user32.GetWindowRect(h, ctypes.byref(out)) != 0
                    and ctypes.windll.dwmapi.DwmGetWindowAttribute(
                        h, 9, ctypes.byref(fr), ctypes.sizeof(fr)) == 0):
                ow = out[2] - out[0]
                fw = fr[2] - fr[0]
                if ow > 0 and fw > 0 and 0.5 < fw / float(ow) < 2.0:
                    sc = fw / float(ow)
        except Exception:
            sc = 1.0
        self._wsc = sc
        return sc

    def _set_win_topmost(self, on):
        """Force real Win32 z-order so the pet stays above the taskbar."""
        try:
            hwnd = int(self.winId())
            user32 = ctypes.windll.user32
            swp_nomove, swp_nosize, swp_showwindow = 0x0002, 0x0001, 0x0040
            user32.SetWindowPos(hwnd, -1 if on else -2, 0, 0, 0, 0,
                                swp_nomove | swp_nosize | swp_showwindow)
        except Exception:
            pass

    def dock(self, edge, hwnd=None):
        label = self.peek_label()
        side = edge in ('left', 'right') and self.outfit in self.edge_peek
        # 窗口上沿 / 下沿用的是同一张"头 + 两个小拳头"的底边立绘，只是那条拳线
        # 对齐到了窗口的边线：人从窗口后面（或下面）探出来，身子被边线遮住。
        art_edge = 'bottom' if edge in ('wtop', 'wbot') else edge
        if not side and (label, art_edge) not in self.peek_cache:
            return                                  # this outfit has no peek art
        self.edge = edge
        self.grabbing = False
        self.blink_active = False
        self.action = None
        self.stop_actions()
        self.pose = 'stand'
        self.prev_expr = None
        self.mix = 1.0
        self.expr = 'normal'
        self._topmost_tick = 0

        # Docked pet must stay in front of the taskbar, regardless of the saved toggle.
        if not (self.windowFlags() & Qt.WindowStaysOnTopHint):
            self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
            self.show()
        self._set_win_topmost(True)

        s = self.screen_rect()
        if side:
            # 探头：窗口整块贴住屏幕边，人一开始藏在屏后，再由缓动自己滑出来，
            # 所以落下去的那一下不会"啪"地换姿势，是先消失、再从边上探头。
            now = time.perf_counter()
            self._pk_t0 = now
            self._pk_last = now
            self._pk_amt = 0.0
            self._pk_hv = 0.0
            self._pk_hover = False
            self._pk_duck_until = 0.0
            self._pk_duck_at = now + random.uniform(*EDGE_DUCK_GAP)
            self._pk_node = None
            left = s.left() if edge == 'left' else s.right() - WIN_W + 1
            # 吸在哪个高度就探在哪个高度：把丢手时人物的中心高度搬到新窗口里。
            # （探头立绘在窗口里垂直居中，所以"窗口中心对上人物中心"就够了）
            g = self.geometry()
            cy = g.top() + CHAR_TOP + CHAR_H / 2.0
            top = cy - WIN_H / 2.0
            win = _win_rect(hwnd, self._win_scale()) if hwnd else None
            if win is not None:
                # 贴的是"应用窗口的边"：人立在窗口外侧、半边身子被窗口的边缘裁掉。
                # 贴窗口左边 → 用朝右的那版立绘（窗口在人的右边），反之亦然。
                left = (win.left() - WIN_W + 1) if edge == 'right' else win.right()
                lo = max(s.top(), win.top())
                hi = min(s.bottom() - WIN_H + 1, win.bottom() - WIN_H + 1)
                if hi >= lo:
                    top = max(lo, min(top, hi))
                else:
                    top = max(s.top(), min(top, s.bottom() - WIN_H + 1))
                self.dock_win = int(hwnd)
                self._dw_dy = int(top - win.top())
                self._dw_lost = 0.0
                self._dw_prev = time.perf_counter()
                self._dw_next = 0.0
            else:
                top = max(s.top(), min(top, s.bottom() - WIN_H + 1))
                self.dock_win = None
            self.move(int(left), int(top))
            self.raise_()
            self.update()
            return
        pm, _ = self.peek_cache[(label, art_edge)]
        minx, maxx, miny, maxy = self.peek_bbox[(label, art_edge)]
        # draw_docked placement inside the window
        if edge in ('bottom', 'wtop', 'wbot'):
            draw_x, draw_y = (WIN_W - pm.width()) // 2, CHAR_TOP
            now0 = time.perf_counter()
            self._bd_hv = 0.0
            self._bd_hover = False
            self._bd_hover_at = now0
            self._bd_last = None
            if edge == 'bottom':
                left = max(s.left(), min(self.x(), s.right() - WIN_W))
                # align the lowest drawn pixel (fist bottom) to the taskbar's top edge
                top = s.bottom() - draw_y - maxy
            else:
                # 对齐到应用窗口的上沿 / 下沿：拳线压在边线上，人在线的上方
                win = _win_rect(hwnd, self._win_scale())
                if win is None:
                    self.edge = None                 # 窗口没了：别留个假吸附状态
                    self.dock_win = None
                    return
                line = win.top() if edge == 'wtop' else win.bottom()
                top = line - draw_y - maxy
                left = max(win.left() + 8,
                           min(self.x(), win.right() - WIN_W - 7))
                self.dock_win = int(hwnd)
                self._dw_dx = int(left - win.left())
                self._dw_line_dy = draw_y + maxy
                self._dw_art_dy = draw_y + miny      # 真正有像素的那截人头，离窗口顶多远
                self._dw_lost = 0.0
                self._dw_prev = time.perf_counter()
                self._dw_next = 0.0
        else:
            draw_x, draw_y = (WIN_W - pm.width()) // 2, (WIN_H - pm.height()) // 2
            # align the fist-side edge of the artwork to the screen edge
            if edge == 'left':
                left = s.left() + 4 - draw_x - minx
            else:
                left = s.right() - 4 - draw_x - maxx
            # keep the artwork just above the taskbar
            top = s.bottom() - 8 - draw_y - maxy
            top = max(s.top(), min(top, s.bottom() - WIN_H))

        if edge in ('wtop', 'wbot'):
            # 只压横向：纵向不能再往屏里推，一推拳线就离开窗口边线了。
            # 但如果线上方确实放不下那截人（窗口贴在屏顶、或比屏幕还高），
            # 就别吸 —— 吸了只会把她压在标题栏上，挡掉那一整条的点击。
            left = max(s.left(), min(left, s.right() - WIN_W + 1))
            if top + draw_y + miny < s.top() - 2:
                self.edge = None
                self.dock_win = None
                return
        self.move(int(left), int(top))
        self.raise_()

    def undock(self):
        if self.edge is None:
            return
        prev = self.edge
        self.edge = None
        self.dock_win = None
        self._dw_lost = 0.0
        # 松开探头状态：透视点击与悬停包络都收回默认
        self._pk_node = None
        self._pk_amt = 0.0
        self._pk_hv = 0.0
        self._pk_hover = False
        self._pk_duck_until = 0.0
        self._bd_hv = 0.0
        self._bd_hover = False
        self._bd_last = None
        if self.testAttribute(Qt.WA_TransparentForMouseEvents):
            self.setAttribute(Qt.WA_TransparentForMouseEvents, False)
        s = self.screen_rect()
        x = max(s.left(), min(self.x(), s.right() - WIN_W))
        # 从探头切回正常站姿时，立绘从"窗口正中"回到"窗口偏下"，顺手补掉这点落差，
        # 不然松手那一刻人会突然往下掉一截。
        dy = 0
        if prev in ('left', 'right') and self.outfit in self.edge_peek:
            dy = int(round(WIN_H / 2.0 - (CHAR_TOP + CHAR_H / 2.0)))
        y = max(s.top(), min(self.y() + dy, s.bottom() - WIN_H))
        self.move(int(x), int(y))
        want_top = bool(self.cfg.get('ontop', True))
        if bool(self.windowFlags() & Qt.WindowStaysOnTopHint) != want_top:
            flags = Qt.FramelessWindowHint | Qt.Tool | (
                Qt.WindowStaysOnTopHint if want_top else Qt.NoItemFlags)
            self.setWindowFlags(flags)
            self.show()
        self._set_win_topmost(want_top)
        self.raise_()
        self.set_expr('normal', crossfade=False)
        self.expr_left = self._expr_gap()

    def maybe_dock(self):
        if not self.can('peek'):
            self.undock()
            return
        g = self.geometry()
        s = self.screen_rect()
        # only side + bottom edges snap (top would render the character upside-down)
        d = {
            'left': g.left() - s.left(),
            'right': s.right() - g.right(),
            'bottom': s.bottom() - g.bottom(),
        }
        edge = min(d, key=d.get)
        if d[edge] <= DOCK_MARGIN:
            self.dock(edge)
            return
        # 屏幕边不够近，就看看是不是丢在了桌面上最上层那个应用窗口的边上。
        # 只认 z 序最上面的窗口：被压住的窗口哪怕边离得很近也不吸（不然会吸到看不见的框），
        # 它要是最大化 / 全屏铺满了桌面，就没有"边"可贴了，只保留桌面边缘吸附。
        top = topmost_app_window(int(self.winId()), self._win_scale())
        if top is None or covers_work_area(top[1], s):
            self.undock()
            return
        hwnd, rc = top
        cy = g.top() + CHAR_TOP + CHAR_H / 2.0          # 人物中心（不是窗口中心）
        bb = self.peek_bbox.get((self.peek_label(), 'bottom'))
        perch_dy = CHAR_TOP + (bb[3] if bb else 95)      # 拳线到窗口顶的距离
        art_h = max(24, (bb[3] - bb[2]) if bb else 80)   # 线上方真正看得见的那截人
        cands = []
        # 左右边：比较"真的吸上去之后窗户会在哪"，而不是到边线的像素距离——
        # 人物有 200px 宽，按中心算会在还差一整条胳膊的时候就被吸走。
        # 跟贴上下沿同理，那条竖边上也得放得下她：窗口被拖出屏幕、或者被缩得
        # 比她还矮（竖向交集为空）就不吸，不然吸上去只会贴在一片空气里。
        v_lo = max(s.top(), rc.top())
        v_hi = min(s.bottom() - WIN_H + 1, rc.bottom() - WIN_H + 1)
        if v_hi >= v_lo and rc.right() >= s.left() and rc.left() <= s.right():
            if rc.top() - WIN_H * 0.55 <= cy <= rc.bottom() + WIN_H * 0.55:
                d_r = abs(g.left() - (rc.left() - WIN_W + 1))    # 贴窗口左边 → 朝右的立绘
                d_l = abs(g.left() - rc.right())                 # 贴窗口右边 → 朝左的立绘
                if d_r <= EDGE_WIN_MARGIN and rc.left() >= s.left() - 4:
                    cands.append((d_r, 'right'))
                if d_l <= EDGE_WIN_MARGIN and rc.right() <= s.right() + 4:
                    cands.append((d_l, 'left'))
        # 上沿 / 下沿：人都落在线的上方，拳线压在线上；横向要跟窗口有交集，
        # 不然会贴到隔壁那一列的窗口去。
        # 还有一条硬门槛：线上方得放得下"看得见的那截人"。窗口贴到屏幕顶、
        # 或者窗口本身比屏幕还高时，这条线后面根本没人站的地方，吸上去只会把她
        # 压在窗口标题栏上 —— 看着像卡死，还挡掉整条标题栏的点击，所以宁可不吸。
        x_ov = min(g.right(), rc.right()) - max(g.left(), rc.left())
        if x_ov >= 60:
            d_t = abs(g.top() - (rc.top() - perch_dy))
            d_b = abs(g.top() - (rc.bottom() - perch_dy))
            room_above_top = rc.top() - art_h - s.top()      # 上沿线以上还留得下几像素
            room_above_bot = rc.bottom() - art_h - s.top()   # 下沿线上方同样要留得下
            if d_t <= EDGE_WIN_VMARGIN and room_above_top >= 0:
                cands.append((d_t, 'wtop'))
            if (d_b <= EDGE_WIN_VMARGIN and rc.bottom() <= s.bottom()
                    and room_above_bot >= 0):
                cands.append((d_b, 'wbot'))
        if cands:
            self.dock(min(cands)[1], hwnd)
        else:
            self.undock()

    def _follow_dock_win(self):
        """吸在应用窗口边上时，窗口被拖走 / 缩放就跟着一起走；窗口没了就自己下来。

        挂在常驻的 30 fps 逻辑帧上，不能挂在 motion_timer 上 —— 贴着上下沿站着
        的时候 motion_timer 是停的（那张趴边图平时是静态画），挂它上面就永远不跟。
        """
        if self.dock_win is None or self.dragging:
            return
        now = time.perf_counter()
        if now < self._dw_next:                    # 最多每 30 ms 问一次系统
            return
        self._dw_next = now + 0.03
        rc = _win_rect(self.dock_win, self._win_scale())
        if rc is None:
            self._dw_lost += now - self._dw_prev
            self._dw_prev = now
            if self._dw_lost >= 0.5:               # 半秒都摸不到窗口：自己下来
                self.dock_win = None
                self.undock()
            return
        self._dw_lost = 0.0
        self._dw_prev = now
        s = self.screen_rect()
        if self.edge in ('wtop', 'wbot'):
            # 贴着窗口的上沿 / 下沿：拳线始终压在窗口边线上，横向跟着窗口走
            line = rc.top() if self.edge == 'wtop' else rc.bottom()
            left = rc.left() + getattr(self, '_dw_dx', 0)
            top = line - getattr(self, '_dw_line_dy', CHAR_TOP)
            left = max(s.left(), min(left, s.right() - WIN_W + 1))
            # 窗口被搬到屏顶外 / 下沿跑出屏幕后，那条边线后面已经站不下人，
            # 这时候自己下来，别一直压在屏幕边上。
            # 判的是"有像素的人头"有没有出屏，不是人整个窗口 —— 她压着窗口上沿时
            # 窗口顶本来就在屏幕外（负坐标），拿窗口顶去判会被误判成越界，一拖就掉。
            if top + getattr(self, '_dw_art_dy', CHAR_TOP) < s.top() - 2 \
                    or line > s.bottom() + 1:
                self.dock_win = None
                self.undock()
                return
        else:
            # 贴着窗口的左边 / 右边：她立在窗口外侧，半边身子被窗口边框裁掉。
            # 纵向只需要在"窗口那段高度"和"屏幕能用那段高度"的交集里挪，别整屏乱跑。
            line_x = rc.left() if self.edge == 'right' else rc.right()
            left = (rc.left() - WIN_W + 1) if self.edge == 'right' else rc.right()
            lo = max(s.top(), rc.top())
            hi = min(s.bottom() - WIN_H + 1, rc.bottom() - WIN_H + 1)
            # 跟上下沿一个规矩：那条边上已经放不下她（窗口被拖出屏幕、或被缩得比她还矮），
            # 就别硬贴在屏边 / 空气里，自己下来。
            if hi < lo or line_x < s.left() - 4 or line_x > s.right() + 4:
                self.dock_win = None
                self.undock()
                return
            top = rc.top() + self._dw_dy
            left = max(s.left(), min(left, s.right() - WIN_W + 1))
            top = max(lo, min(top, hi))
        if (left, top) != (self.x(), self.y()):
            self.move(int(left), int(top))
            self.update()
            self._dw_moved_at = now                # 窗口正在动：临时提到 60 fps 跟得更顺

    # ---------------- tray / menus ----------------
    def build_tray(self):
        self.tray = QSystemTrayIcon(QIcon(res_path('tray.png')), self)
        self.tray.setToolTip("猫耳山田凉桌宠")
        # 不挂原生 QMenu：右键直接弹自己画的玻璃卡，见 show_menu()
        self.tray.activated.connect(self.on_tray_activated)
        self.tray.show()

    def notify(self, title, text):
        """桌面通知统一走自绘玻璃条（右下角），不再用系统原生通知气泡。"""
        try:
            if getattr(self, '_avatar_pm', None) is None:
                self._avatar_pm = QPixmap(res_path('tray.png'))
            ui.toast(title, text, self._avatar_pm, secs=5.5)
        except Exception:
            pass

    def action_label(self):
        if self.action is None:
            return '站姿中'
        for k, label in ACTION_MENU:
            if k == self.action:
                return label
        return ''

    def menu_spec(self):
        """菜单结构：用胶囊标签代替子菜单，选中态靠高亮胶囊表达。"""
        spec = [('header', 'YAMADA RYO', self.action_label())]
        spec.append(('item', 'chat', '跟她说话', False, '说'))
        spec.append(('sep',))
        if len(self.outfits) > 1:
            spec.append(('label', '换装'))
            spec.append(('chips', [(o, OUTFIT_NAMES.get(o, o), o == self.outfit)
                                   for o in self.outfits]))
        spec.append(('label', '动作'))
        chips = [('@stand', '站姿', self.action is None)]
        for name, label in ACTION_MENU:
            if self.can(name):
                chips.append((name, label, self.action == name))
        spec.append(('chips', chips))
        spec.append(('sep',))
        timers, memos = self.tasks.count()
        todo = timers + memos
        spec.append(('item', 'tasks', '任务列表', self.panel_visible('tasks'),
                     str(todo) if todo else '>'))
        spec.append(('item', 'memo', '备忘录', self.panel_visible('memo'), '>'))
        spec.append(('item', 'look', '外观设置', self.panel_visible('look'), '>'))
        spec.append(('item', 'llm', '对话模型', self.panel_visible('llm'),
                     '已开' if pet_llm.enabled(self.cfg.get('llm')) else '>'))
        spec.append(('item', 'settings', '提醒设置', self.panel_visible('settings'), '>'))
        spec.append(('sep',))
        spec.append(('item', 'hide', '隐藏到托盘', False, ''))
        spec.append(('item', 'quit', '退出', False, ''))
        return spec

    def show_menu(self, gpos):
        old = self._menu
        if old is not None:
            try:
                old.close()
            except Exception:
                pass
        m = ui.MenuCard(self.menu_spec())
        m.chosen.connect(self.menu_choose)
        self._menu = m
        m.popup(gpos)

    # 面板项在菜单里统一当开关用：开着点一下就收起来。
    # 以前这里只会 open，第二次点只是把窗口抬到最前，看着像「关不掉」。
    PANEL_ATTR = {'tasks': 'tasklist', 'memo': 'memo', 'look': 'look',
                  'llm': 'model_panel', 'settings': 'settings'}

    def panel_visible(self, key):
        w = getattr(self, self.PANEL_ATTR.get(key, ''), None)
        return bool(w is not None and w.isVisible())

    def toggle_panel(self, key):
        w = getattr(self, self.PANEL_ATTR.get(key, ''), None)
        if w is not None and w.isVisible():
            if key == 'memo':
                try:
                    w.save()
                except Exception:
                    pass
            w.close()
            return False
        fn = getattr(self, 'open_' + {'tasks': 'tasklist', 'memo': 'memo',
                                      'look': 'look_panel',
                                      'llm': 'model_panel',
                                      'settings': 'reminder_settings'}[key])
        fn()
        return True

    def menu_choose(self, key):
        self._menu = None
        if key in self.outfits:
            self.set_outfit(key)
        elif key == '@stand':
            self.stand_up()
        elif key == 'chat':
            self.open_chat()
        elif key in dict(ACTION_MENU):
            self.start_action(key)
        elif key in self.PANEL_ATTR:
            self.toggle_panel(key)
        elif key == 'hide':
            self.hide()
        elif key == 'quit':
            self.quit_app()

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.toggle_visible()
        elif reason == QSystemTrayIcon.DoubleClick:
            self.pet_head()
        elif reason == QSystemTrayIcon.Context:
            self.show_menu(QCursor.pos())

    def set_outfit(self, outfit):
        if outfit == self.outfit or outfit not in self.outfits:
            return
        self.outfit = outfit
        self.undock()
        self.grabbing = False
        self.stop_actions()
        self.action = None
        self.pose = 'stand'
        self.prev_expr = None
        self.mix = 1.0
        self.expr = 'normal'
        self.say("……换、换衣服了。", frames=90)
        self.save_cfg()

    def toggle_outfit(self):
        if len(self.outfits) < 2:
            return
        i = self.outfits.index(self.outfit)
        self.set_outfit(self.outfits[(i + 1) % len(self.outfits)])

    def toggle_visible(self):
        on = not self.isVisible()
        if not on:
            # 桌宠收进托盘时，面板不该继续挂在桌面上（那时它们既没有入口可关，
            # 也会挡住别人点右键菜单）。
            self.close_panels()
        self.setVisible(on)
        if on:
            self.raise_()

    def close_panels(self):
        for key in self.PANEL_ATTR:
            w = getattr(self, self.PANEL_ATTR[key], None)
            if w is not None and w.isVisible():
                if key == 'memo':
                    try:
                        w.save()
                    except Exception:
                        pass
                w.close()

    def toggle_ontop(self):
        on = not bool(self.windowFlags() & Qt.WindowStaysOnTopHint)
        if not on and self.edge is not None:
            self.undock()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool |
                            (Qt.WindowStaysOnTopHint if on else Qt.NoItemFlags))
        self.show()
        self._set_win_topmost(on)
        self.raise_()
        if self.memo is not None:
            was_visible = self.memo.isVisible()
            self.memo.sync_ontop(on)
            if was_visible:
                self.memo.show()
        if self.reminder_dialog is not None:
            self.reminder_dialog.sync_ontop(on)
        if self.settings is not None:
            was_visible = self.settings.isVisible()
            self.settings.sync_ontop(on)
            if was_visible:
                self.settings.show()
        if self.tasklist is not None:
            was_visible = self.tasklist.isVisible()
            self.tasklist.sync_ontop(on)
            if was_visible:
                self.tasklist.show()
        if self.look is not None:
            was_visible = self.look.isVisible()
            self.look.sync_ontop(on)
            if was_visible:
                self.look.show()
        self.save_cfg()

    def quit_app(self):
        self.undock()
        if self.reminder_dialog is not None:
            self.reminder_dialog.close()
        if self.memo is not None:
            self.memo.save()
        if self.settings is not None:
            self.settings.close()
        if self.tasklist is not None:
            self.tasklist.close()
        if self.look is not None:
            self.look.close()
        self.save_cfg()
        for t in list(ui.Toast._live):
            try:
                t.close()
            except Exception:
                pass
        self.tray.hide()
        QApplication.quit()

    # ---------------- painting ----------------
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setRenderHint(QPainter.Antialiasing)

        if self.edge is not None:
            self.draw_docked(p)
        elif self.grabbing and self.can('grab'):
            self.draw_grabbed(p)
        else:
            # Real-time phase: the 30 fps logic clock would step the motion a whole
            # pixel at a time. 1.5 units/s keeps the old breathing / drift speed.
            now = time.perf_counter()
            t = (now - self._t0) * 1.5
            # while walking the two drawn frames already carry the gait, so damp
            # the idle breathing / drift instead of stacking a second sway on top
            calm = 0.35 if self.action == 'walk' else (0.55 if self.action else 1.0)
            breathe = 1.0 + 0.007 * math.sin(t * 1.05) * calm
            sway = 1.3 * math.sin(t * 0.55 + 0.8) * calm
            tilt = 0.6 * math.sin(t * 0.6 + 0.4) * calm
            groove = 0.0
            sx = sy = breathe
            if self.land_left > 0:                       # squash & stretch on touchdown
                k = self.land_left / 10.0
                squash = 1.0 - 0.055 * math.sin(math.pi * k)
                sx *= 1.0 + (1.0 - squash)
                sy *= squash
            # Live2D 式动作：形变来自 action_fx 的连续曲线，env 在两端都收到 0，
            # 所以动作是从站立"长"出来的，结束时又完全缩回站立，没有一帧是硬跳。
            a_ft, a_env = self.action_env(now)
            if self.action is not None and self.action != 'walk':
                ddx, ddy, drot, dsx, dsy = action_fx.pose(self.action, a_ft, a_env)
                sway += ddx
                groove += ddy
                tilt += drot
                sx *= dsx
                sy *= dsy
            if self.action == 'walk' and self.walk_settle <= 0.0:
                # Landing dip: each contact pose is a foot touching down, so drop
                # the whole body 3 px on the beat and ease back up over the first
                # 55% of the step. walk_step_left counts down within the beat.
                phase = 1.0 - max(0.0, min(1.0,
                                  self.walk_step_left / WALK_BEAT_SECS))
                groove += WALK_DIP_PX * max(0.0, 1.0 - phase / WALK_DIP_RECOVER)
            cx = WIN_W / 2.0 + sway
            cy = CHAR_TOP + CHAR_H / 2.0 + groove
            frames = self.display_frames()
            eyes = None
            open_eye = ('normal', 'blush', 'surprised')
            if (len(frames) == 1 and not self.blink_active and self.action is None
                    and self.expr in open_eye
                    and (self.prev_expr is None or self.prev_expr in open_eye)):
                eyes = self.eyes.get(self.key())
            # ears + loose strands: a local top-only sway. Grabbed / docked /
            # action poses keep their own motion, so leave them alone.
            sway_ears = (self.pose == 'stand' and self.action is None
                         and not self.dragging and self.edge is None
                         and not self.grabbing)
            ear_x = 0.0
            if sway_ears:
                ear_x = EAR_SWAY_AMP * math.sin(t * EAR_SWAY_SPEED + 1.3)
                if self.ear_twitch_at is not None:
                    k = (now - self.ear_twitch_at) / EAR_TWITCH_SECS
                    if 0.0 <= k <= 1.0:
                        ear_x += (EAR_TWITCH_AMP * math.sin(math.pi * k)
                                  * math.sin(3.0 * math.pi * k))
            # Which way the body is turned. Multiplying the horizontal scale by
            # this flips the sprite, its baked shadow and (below) the gaze offset
            # in one go - the sprite centre stays exactly where it was.
            mix = self.face_mix(now)
            side = 1.0 if mix > 0 else -1.0
            # 过渡的残影：旧姿势压在新姿势上面淡出，两层用的是同一套变换，所以
            # 残影不会跟着漂。新姿势始终满不透明，淡出的旧姿势把它"盖住"再让开，
            # 于是画面是旧→新的连续叠化，不会透出桌面、也不会硬跳。
            ghost = self.fade_amount(now)
            cur_op = 1.0
            for pm, sh, op in frames:
                p.save()
                p.translate(cx, cy)
                p.rotate(tilt)
                p.scale(sx * mix, sy)
                if sway_ears:
                    # Always the cached frame - even at amp 0 - so crossing zero never
                    # swaps between two different blit paths. The frame's body lands on
                    # exactly the same integer spot as the plain sprite path below, so
                    # the swap is invisible instead of a 0.5 px nudge.
                    fr = self.sway_frame(pm, sh, ear_x)
                    p.setOpacity(op * cur_op)
                    p.drawPixmap(QPointF(int(-pm.width() / 2) - SWAY_PAD,
                                         int(-pm.height() / 2) - SWAY_PAD), fr)
                else:
                    p.setOpacity(op * 0.30 * cur_op)
                    p.drawPixmap(int(-pm.width() / 2) + 6, int(-pm.height() / 2) + 9, sh)
                    p.setOpacity(op * cur_op)
                    p.drawPixmap(int(-pm.width() / 2), int(-pm.height() / 2), pm)
                if eyes:
                    # the whole frame is mirrored, so the gaze offset has to be
                    # flipped with it or she would look away from the cursor
                    self.draw_eyes(p, eyes, pm, side)
                p.restore()
            p.setOpacity(1.0)

            # 表情动效：无语的汗滴、困倦的 Zzz。只在站定、没在眨眼、没在过渡时画，
            # 免得山田凉一边闭眼一边流汗
            if (frames and self.pose == 'stand' and self.action is None
                    and not self.dragging and not self.blink_active
                    and self.prev_expr is None
                    and self.expr in ('speechless', 'sleepy')):
                pmf = frames[0][0]
                self.draw_expr_fx(p, now, cx, cy, pmf.width() * sx * mix,
                                  pmf.height() * sy, tilt)

            # 旧姿势压在顶层淡出：新姿势始终不透明，桌面不会从人身上透出来
            if ghost > 0.02 and self._fade_prev:
                for pm2, sh2, op2 in self._fade_prev:
                    p.save()
                    p.translate(cx, cy)
                    p.rotate(tilt)
                    p.scale(sx * mix, sy)
                    p.setOpacity(ghost * op2)
                    p.drawPixmap(int(-pm2.width() / 2), int(-pm2.height() / 2), pm2)
                    p.restore()
                p.setOpacity(1.0)

            # 动作特效：翻页、音符、手柄光、杯里气泡、拨弦火星、落脚灰
            if self.action and frames:
                pm0 = frames[0][0]
                cos_t, sin_t = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
                pw, ph = pm0.width() * sx * mix, pm0.height() * sy

                def project(u, v):
                    ax = (u - 0.5) * pw
                    ay = (v - 0.5) * ph
                    return QPointF(cx + ax * cos_t - ay * sin_t,
                                   cy + ax * sin_t + ay * cos_t)

                if self.action == 'walk':
                    if self.walk_settle <= 0.0:
                        sp = 1.0 - max(0.0, min(1.0, self.walk_step_left / WALK_BEAT_SECS))
                        action_fx.draw(p, 'walk', now, 1.0, project, sp)
                elif a_env > 0.004:
                    sheet = {'pm': pm0, 'cx': cx, 'cy': cy,
                             'sx': sx * mix, 'sy': sy,
                             'ox': int(-pm0.width() / 2), 'oy': int(-pm0.height() / 2)}
                    action_fx.draw(p, self.action, a_ft, a_env, project,
                                   book=self.outfit, sheet=sheet)
                p.setOpacity(1.0)


        if self.bubble_text and self.bubble_alpha > 0:
            self.draw_bubble(p)
        p.end()

    def draw_expr_fx(self, p, now, cx, cy, w, h, tilt=0.0):
        """表情的小动效：无语时太阳穴滑下一滴汗，困倦时头顶冒 Zzz。

        坐标按立绘比例给（0~1），跟着缩放和倾斜一起变换，所以拖动、缩放都贴着脸；
        水平镜像通过 w 的符号带进来，翻到另一边时特效也跟着翻。
        """
        r = math.radians(tilt)
        ct, st = math.cos(r), math.sin(r)

        def at(u, v):
            ax, ay = (u - 0.5) * w, (v - 0.5) * h
            return QPointF(cx + ax * ct - ay * st, cy + ax * st + ay * ct)

        s = abs(h) / 960.0 * 2.3       # 立绘高 960，但人物只占窗口一小块，放大到看得见
        k0 = now                       # 用绝对时间做相位，_t0 会被眨眼/动作重置，不能当动画时钟
        if self.expr == 'speechless':
            k = (k0 % 2.1) / 2.1
            alpha = (math.sin(math.pi * min(1.0, k * 1.2)) ** 0.55) * 0.95
            if alpha < 0.03:
                return
            pos = at(0.662 + 0.010 * math.sin(k * 7.0), 0.300 + 0.090 * k)
            dw, dh = 16.0 * s, 22.0 * s
            p.save()
            p.translate(pos)
            p.rotate(tilt * 0.5)
            p.setOpacity(alpha)
            drop = QPainterPath(QPointF(0.0, -dh * 0.58))
            drop.cubicTo(dw * 0.62, -dh * 0.06, dw * 0.52, dh * 0.40, 0.0, dh * 0.44)
            drop.cubicTo(-dw * 0.52, dh * 0.40, -dw * 0.62, -dh * 0.06, 0.0, -dh * 0.58)
            g = QLinearGradient(0.0, -dh * 0.58, 0.0, dh * 0.44)
            g.setColorAt(0.0, QColor(182, 224, 248))
            g.setColorAt(1.0, QColor(84, 158, 212))
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(g))
            p.drawPath(drop)
            p.setBrush(QColor(255, 255, 255, 205))
            p.drawEllipse(QPointF(-dw * 0.15, -dh * 0.02), dw * 0.12, dh * 0.15)
            p.restore()
        elif self.expr == 'sleepy':
            # 手绘折线 Z：圆头描边，越飘越大越淡，比直接印一个粗体字软得多
            span = 3.0
            for i in range(3):
                k = ((k0 / span) + i / 3.0) % 1.0
                alpha = (1.0 - k) ** 1.35 * 0.92
                if alpha < 0.05:
                    continue
                pos = at(0.596 + 0.118 * k, 0.138 - 0.132 * k)
                sz = (32.0 + 40.0 * k) * s
                zw, zh = sz * 0.34, sz * 0.40
                p.save()
                p.translate(pos)
                p.rotate(-12.0 - 8.0 * k)
                p.setOpacity(alpha)
                p.setPen(QPen(QColor(74, 102, 142), max(1.4, sz * 0.18),
                              Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.setBrush(Qt.NoBrush)
                z = QPainterPath()
                z.moveTo(-zw, -zh)
                z.lineTo(zw, -zh)
                z.lineTo(-zw, zh)
                z.lineTo(zw, zh)
                # 先垫一圈白边，压在头发上也认得出来
                p.setPen(QPen(QColor(255, 255, 255), max(1.4, sz * 0.18) + 2.1,
                              Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.drawPath(z)
                p.setPen(QPen(QColor(74, 102, 142), max(1.4, sz * 0.18),
                              Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.drawPath(z)
                p.restore()

    def sway_frame(self, pm, sh, amp):
        """Return a cached, complete sprite frame for this amount of ear drift.

        49 frames (one per 0.25px of drift) are built lazily; the live paint
        loop is then a dict lookup plus ONE drawPixmap. No per-frame strip math,
        no offscreen rebuild, hence no dropped frames and no seam bars.
        """
        idx = max(-EAR_FRAME_N, min(EAR_FRAME_N, int(round(amp / EAR_FRAME_STEP))))
        group = (id(pm), pm.width(), pm.height())
        if group != self._sway_group:
            self._sway_group = group
            self._sway_frames = {}
        fr = self._sway_frames.get(idx)
        if fr is None:
            fr = self._render_sway_frame(pm, sh, idx * EAR_FRAME_STEP)
            self._sway_frames[idx] = fr
        return fr

    @staticmethod
    def _rgba_layer(pix):
        """QPixmap -> float32 (h, w, 4) in premultiplied BGRA (Qt's native order)."""
        im = pix.toImage().convertToFormat(QImage.Format_ARGB32_Premultiplied)
        w, h = im.width(), im.height()
        b = im.bits()
        b.setsize(im.byteCount())
        a = np.frombuffer(b, np.uint8).reshape(h, im.bytesPerLine() // 4, 4)[:, :w, :]
        return a.astype(np.float32), w, h

    def _ear_zones(self, pm):
        """Locate the two cat-ear tips of this sprite, in sprite pixels.

        Scanned once per sprite: the top EAR_ZONE_H band is reduced to a
        per-column "first solid row" profile, and the two tallest separated bumps
        in that profile are the ear tips. Returns (cx, ey, halfw, reach) tuples;
        an empty list means "nothing to sway", which is always safe.
        """
        w, h = pm.width(), pm.height()
        key = (id(pm), w, h)
        hit = self._ear_cache.get(key)
        if hit is not None:
            return hit

        zones = []
        img = pm.toImage().convertToFormat(QImage.Format_ARGB32_Premultiplied)
        bits = img.bits()
        bits.setsize(img.byteCount())
        alpha = np.frombuffer(bits, np.uint8).reshape(h, img.bytesPerLine() // 4, 4)[:, :w, 3]
        solid = alpha > 12
        rows = np.where(solid.any(axis=1))[0]
        if len(rows):
            ytop = int(rows[0])
            band = solid[ytop:ytop + max(4, int(round(h * EAR_ZONE_H)))]
            if band.shape[0] >= 3:
                has = band.any(axis=0)
                # first solid row per column, relative to ytop
                first = np.where(has, np.argmax(band, axis=0), 9999)
                if has.sum() >= 2:
                    base = float(np.median(first[has]))
                    bumps = np.where(first < max(1.5, base * 0.62))[0]
                    clusters = []
                    if len(bumps):
                        start = prev = int(bumps[0])
                        gap = max(2, int(round(w * 0.028)))
                        for x in bumps[1:]:
                            x = int(x)
                            if x - prev > gap:
                                clusters.append((start, prev))
                                start = x
                            prev = x
                        clusters.append((start, prev))
                    scored = []
                    for x0, x1 in clusters:
                        if (x1 - x0 + 1) < max(2, int(round(w * 0.022))):
                            continue                       # too thin: noise, not an ear
                        seg = first[x0:x1 + 1]
                        scored.append((int(seg.min()), -(x1 - x0), x0, x1))
                    scored.sort()
                    for top_rel, _neg, x0, x1 in scored[:2]:
                        cx = int(np.argmin(first[x0:x1 + 1]) + x0)
                        ey = ytop + int(top_rel)
                        halfw = max(2.0, (x1 - x0 + 1) * 0.62)
                        reach = max(3.0, min(float(band.shape[0] - top_rel),
                                             h * EAR_ZONE_REACH))
                        zones.append((cx, ey, halfw, reach))
        self._ear_cache[key] = zones
        return zones

    def _sway_layers(self, pm, sh):
        """float32 copies of the sprite + shadow, reused across the whole frame
        table (they only depend on the sprite, not on the amount of drift)."""
        group = (id(pm), pm.width(), pm.height())
        cache = self.__dict__.get('_sway_layer_cache')
        if cache is None or cache[0] != group:
            cache = (group, self._rgba_layer(pm)[0], self._rgba_layer(sh)[0])
            self._sway_layer_cache = cache
        return cache[1], cache[2]

    def _render_sway_frame(self, pm, sh, amp):
        """One complete sprite frame with only the two ear tips nudged sideways.

        The displacement lives in a soft cone around each detected tip: full at
        the tip, fading to exactly zero at the cone edge. Every pixel outside the
        cones is copied from the source bitmap, and the shadow is never bent, so
        the face, bangs, body and feet cannot move or shimmer by even one unit.
        Sampling is bilinear in premultiplied BGRA, so the drift stays sub-pixel
        and the bend is continuous instead of banded.
        """
        w, h = pm.width(), pm.height()
        pad = SWAY_PAD
        src, shd = self._sway_layers(pm, sh)
        H, W = h + 2 * pad, w + 2 * pad

        body = src.copy()                                   # untouched by default
        zones = self._ear_zones(pm) if abs(amp) > 1e-4 else []
        if zones:
            # Work only on the few rows / columns that hold the tips: the whole
            # sprite is 117x176, the ear band is ~24 rows, so this is ~10x less
            # arithmetic than deforming the full canvas.
            y0 = max(0, int(min(ey for _, ey, _, _ in zones)))
            y1 = min(h, int(round(max(ey + rc for _, ey, _, rc in zones))) + 2)
            x0 = max(0, int(min(cx - hw for cx, _, hw, _ in zones)) - 2)
            x1 = min(w, int(round(max(cx + hw for cx, _, hw, _ in zones))) + 3)
            if y1 > y0 + 1 and x1 > x0 + 1:
                sub = src[y0:y1, x0:x1]
                sh_, sw_ = sub.shape[0], sub.shape[1]
                ys = np.arange(y0, y1, dtype=np.float32)[:, None]
                xs = np.arange(x0, x1, dtype=np.float32)[None, :]
                weight = np.zeros((sh_, sw_), np.float32)
                for cx, ey, halfw, reach in zones:
                    f = np.clip((ys - ey) / reach, 0.0, 1.0)     # 0 tip -> 1 base
                    fade = (1.0 - f) ** 1.45                     # tip moves, base pinned
                    spread = halfw * (0.42 + 0.58 * f)           # cone widens downward
                    lateral = np.clip(1.0 - np.abs(xs - cx) / np.maximum(spread, 1e-3),
                                      0.0, 1.0)
                    cone = lateral * fade * (ys <= ey + reach)
                    weight = np.maximum(weight, cone)
                weight *= (sub[..., 3] > 6)                      # real pixels only

                dx = (amp * weight).astype(np.float32)           # 0 outside the cones
                xi = xs - dx
                x0i = np.floor(xi).astype(np.int32)
                frac = (xi - x0i)[..., None]
                c0 = np.clip(x0i - x0, 0, sw_ - 1)               # relative to the crop
                c1 = np.clip(x0i - x0 + 1, 0, sw_ - 1)
                rws = np.arange(sh_)[:, None]
                bent = sub[rws, c0] * (1.0 - frac) + sub[rws, c1] * frac
                moved = weight > 0.0
                if moved.any():
                    blk = sub.copy()
                    blk[moved] = bent[moved]                     # rest stays exact
                    body[y0:y1, x0:x1] = blk

        under = np.zeros((H, W, 4), np.float32)
        under[pad + 9:pad + 9 + h, pad + 6:pad + 6 + w] = shd * 0.30   # never bent
        over = np.zeros((H, W, 4), np.float32)
        over[pad:pad + h, pad:pad + w] = body
        # body over shadow, both premultiplied
        canvas = over + under * (1.0 - over[..., 3:4] / 255.0)

        buf = np.clip(canvas, 0, 255).astype(np.uint8)
        img = QImage(buf.tobytes(), W, H, W * 4, QImage.Format_ARGB32_Premultiplied)
        return QPixmap.fromImage(img.copy())

    def draw_eyes(self, p, eyes, pm, face=1.0):
        """Live2D-ish gaze. Each painted pupil is covered by an iris-coloured ellipse and
        the pupil sprite is stamped on top at an offset driven by the cursor. Everything is
        drawn in source (640x960) space so the pupil stays crisp instead of being
        resampled down to a 3px blob first. `face` is the sign of the horizontal
        flip currently applied to the sprite: the offset is mirrored with it so the
        gaze still follows the cursor on screen."""
        kx = pm.width() / float(CW)
        ky = pm.height() / float(CH)
        p.save()
        p.translate(-pm.width() / 2.0, -pm.height() / 2.0)
        p.scale(kx, ky)
        p.setPen(Qt.NoPen)
        for e in eyes:                                  # hide the baked-in pupil
            g = QLinearGradient(e['cx'], e['cy'] - e['ry'], e['cx'], e['cy'] + e['ry'])
            g.setColorAt(0.0, e['top'])
            g.setColorAt(1.0, e['bottom'])
            p.setBrush(QBrush(g))
            p.drawEllipse(QPointF(e['cx'], e['cy']), e['rx'], e['ry'])
        for e in eyes:                                  # stamp it again, looking at the mouse
            p.drawPixmap(QPointF(e['x'] + self.eye_dx * e['maxdx'] * face,
                                 e['y'] + self.eye_dy * e['maxdy']), e['pm'])
        p.restore()

    def draw_grabbed(self, p):
        """Held up by the scruff: the whole body hangs from a pivot above the head and
        swings as a damped pendulum, so moving the cursor actually makes her dangle."""
        pm, sh = self.grab_cache[self.outfit]
        pivot_x = WIN_W / 2.0
        pivot_y = CHAR_TOP - 1                          # so the feet still land inside
        bob = 1.4 * math.sin(self.t * 2.4)              # slight up/down dangle
        p.save()
        p.translate(pivot_x, pivot_y)
        p.rotate(self.grab_ang)
        p.translate(0, CHAR_H * 0.5 + bob)
        sc = 1.0 + 0.004 * math.sin(self.t * 2.4)
        p.scale(sc, sc)
        p.setOpacity(0.30)
        p.drawPixmap(int(-pm.width() / 2) + 6, int(-pm.height() / 2) + 9, sh)
        p.setOpacity(1.0)
        p.drawPixmap(int(-pm.width() / 2), int(-pm.height() / 2), pm)
        p.restore()

    def _bot_hover_test(self, now, rect):
        """鼠标是不是落在贴底时"看得见的那个人"身上。

        rect 是立绘在窗口里的矩形（窗口坐标）；只算上 92%，
        底下那一小条是压在任务栏上的拳头，鼠标路过不该乱触发。
        """
        g = self.geometry()
        r = QRectF(g.left() + rect.left(), g.top() + rect.top(),
                   rect.width(), rect.height() * 0.92)
        pos = QCursor.pos()
        on = r.contains(QPointF(pos.x(), pos.y()))
        if on and not self._bd_hover:
            self._bd_hover_at = now              # 摸上来这一下 → 星光从头爆
        self._bd_hover = on
        return on

    def _bot_drive(self, now, rect):
        """推进贴底悬停包络，返回 0..1。鼠标移开时整个特效跟着收回去。"""
        if self._bd_last is None:
            self._bd_last = now
        dt = min(0.05, max(0.0, now - self._bd_last))
        self._bd_last = now
        on = self._bot_hover_test(now, rect)
        k = 1.0 - math.exp(-dt / EDGE_HOVER_TAU)
        self._bd_hv += ((1.0 if on else 0.0) - self._bd_hv) * k
        return self._bd_hv

    def draw_docked(self, p):
        if self.edge in ('left', 'right') and self.outfit in self.edge_peek:
            self.draw_edge_peek(p)
            return
        label = self.peek_label()
        art_edge = 'bottom' if self.edge in ('wtop', 'wbot') else self.edge
        if (label, art_edge) not in self.peek_cache:
            return
        pm, sh = self.peek_cache[(label, art_edge)]
        bb = self.peek_bbox[(label, art_edge)]
        x = int((WIN_W - pm.width()) / 2)
        y = CHAR_TOP if art_edge == 'bottom' else int((WIN_H - pm.height()) / 2)
        p.setOpacity(0.30)
        p.drawPixmap(x + 6, y + 9, sh)
        p.setOpacity(1.0)
        p.drawPixmap(x, y, pm)
        # 贴底（任务栏 / 窗口上沿下沿）的星光：跟左右探头同一套规矩 ——
        # 平时只有拳沿那一点点接触暖光，鼠标摸到人身上才爆星 + 挂一颗慢慢眨。
        # 传"真的有像素"的那块矩形（不是画布矩形），光和星星才贴着人，
        # 不会顺着透明画布飘到任务栏下面去。
        if art_edge == 'bottom':
            now = time.perf_counter()
            rect = QRectF(x + bb[0], y + bb[2],
                          max(1, bb[1] - bb[0]), max(1, bb[3] - bb[2]))
            hv = self._bot_drive(now, rect)
            action_fx.bottom_spark(p, now - self._bd_hover_at, hv, rect)

    # ---------------- 屏幕边缘探头 ----------------
    def _peek_hover_test(self, now):
        """鼠标是不是落在"看得见的那半个身子"上（只算窗口内被裁剩的部分）。"""
        node = self._pk_node
        if node is None or self._pk_amt < 0.55:
            self._pk_hover = False
            return False
        x, y, w, h = node
        vis_l = max(0, x)
        vis_r = min(WIN_W, x + w)
        if vis_r - vis_l < 6:
            self._pk_hover = False
            return False
        g = self.geometry()
        # 上方 85% 才算"人"：底下一小条是毛衣下摆，鼠标路过不该乱触发
        rect = QRectF(g.left() + vis_l, g.top() + y, vis_r - vis_l, h * 0.85)
        pos = QCursor.pos()
        on = (rect.left() <= pos.x() <= rect.right()
              and rect.top() <= pos.y() <= rect.bottom())
        if on and not self._pk_hover:
            self._pk_hover_at = now
            self._pk_duck_until = 0.0          # 被摸到就不躲了
        self._pk_hover = on
        return on

    def _peek_drive(self, now):
        """推进探头的一阶缓动，返回 (探出量 0..1, 悬停包络 0..1)。"""
        if self._pk_last is None:
            self._pk_last = now
        dt = min(0.05, max(0.0, now - self._pk_last))
        self._pk_last = now
        hover = self._peek_hover_test(now)
        k = 1.0 - math.exp(-dt / EDGE_HOVER_TAU)
        self._pk_hv += ((1.0 if hover else 0.0) - self._pk_hv) * k
        target = 0.0 if now < self._pk_duck_until else 1.0
        k2 = 1.0 - math.exp(-dt / EDGE_SPRING_TAU)
        self._pk_amt += (target - self._pk_amt) * k2
        return self._pk_amt, self._pk_hv

    def draw_edge_peek(self, p):
        """贴屏时的探头：立绘从屏幕边后面探出来，鼠标落上去会再往外探一点 + 星星。"""
        pm, _sh = self.edge_peek[self.outfit][self.edge]
        now = time.perf_counter()
        amt, hv = self._peek_drive(now)
        w, h = pm.width(), pm.height()

        base_y = (WIN_H - h) / 2.0        # 立绘在窗口里垂直居中：贴在屏边哪个高度都居中
        y = int(round(base_y + 1.1 * math.sin(now * 1.9) * amt))   # 探头时的轻微浮动
        pull = int(round(EDGE_PEEK_PULL.get(self.outfit, 0) * amt))  # 把立绘自带的透明留白推出屏外
        if self.edge == 'left':
            x = -int(round((1.0 - amt) * w)) - pull
            anchor = 0.0
        else:
            x = int(round((1.0 - amt) * w)) + (WIN_W - w) + pull
            anchor = float(WIN_W)
        self._pk_node = (x, y, w, h)

        # 悬停：绕"贴屏那条边"的底角放大并抬一点头，像真的又多探出半张脸
        sc = 1.0 + (EDGE_HOVER_SCALE - 1.0) * hv
        rot = EDGE_HOVER_TILT * hv * (1.0 if self.edge == 'left' else -1.0)
        p.save()
        p.translate(anchor, y + h)
        p.rotate(rot)
        p.scale(sc, sc)
        p.translate(-anchor, -(y + h))
        p.drawPixmap(x, y, pm)
        p.restore()

        # 悬停特效：屏沿一道暖光 + 头边几颗四角星（全部按窗口自身坐标画）
        if hv > 0.02:
            action_fx.peek_spark(p, now - self._pk_hover_at, hv,
                                 QRectF(x, y, w, h), self.edge)

        # 人整个退到屏后时，窗口不该再吃掉那块区域的点击
        hidden = amt < 0.22
        want_pass = bool(hidden)
        if self.testAttribute(Qt.WA_TransparentForMouseEvents) != want_pass:
            self.setAttribute(Qt.WA_TransparentForMouseEvents, want_pass)

    def wrap_text(self, text, font, max_w):
        fm = QFontMetrics(font)
        lines, cur = [], ""
        for ch in text:
            if fm.horizontalAdvance(cur + ch) > max_w and cur:
                lines.append(cur)
                cur = ch
            else:
                cur += ch
        if cur:
            lines.append(cur)
        return lines

    def draw_bubble(self, p):
        a = int(255 * self.bubble_alpha)
        font = QFont(UI_FONT)
        font.setPixelSize(13)
        font.setBold(False)
        p.setFont(font)
        fm = QFontMetrics(font)

        max_tw = WIN_W - 36
        lines = self.wrap_text(self.bubble_text, font, max_tw)
        line_h = fm.height() + 2
        tw = max(fm.horizontalAdvance(l) for l in lines)
        pad_x, pad_y = 10, 8
        bw = min(tw + pad_x * 2, WIN_W - 12)
        bh = line_h * len(lines) + pad_y * 2
        bx = int((WIN_W - bw) / 2)
        by = 8
        bw, bh = int(bw), int(bh)
        line_h = int(line_h)

        path = QPainterPath()
        path.addRoundedRect(bx, by, bw, bh, 11, 11)
        p.setPen(QPen(QColor(120, 140, 170, a), 1))
        p.setBrush(QBrush(QColor(255, 255, 255, int(246 * self.bubble_alpha))))
        p.drawPath(path)
        tail = QPainterPath()
        tx = WIN_W // 2
        tail.moveTo(tx - 8, by + bh - 2)
        tail.lineTo(tx, by + bh + 10)
        tail.lineTo(tx + 8, by + bh - 2)
        tail.closeSubpath()
        p.drawPath(tail)

        p.setPen(QColor(48, 58, 74, a))
        for i, line in enumerate(lines):
            p.drawText(bx, by + pad_y + i * line_h, bw, line_h, Qt.AlignCenter, line)

    # ---------------- interaction ----------------
    def _warm_voice(self):
        """启动几秒后，在后台把语音模型加载好；没有模型就算了。"""
        try:
            if not self.voice.available():
                return
            self._warm = WarmThread(self.voice, self)
            self._warm.start()
        except Exception:
            self._warm = None

    def open_chat(self):
        """点一下角色：头顶弹出输入条，跟她说话。"""
        self.undock()
        if self.chatbar is None:
            self.chatbar = ChatBar(self)
        try:
            self.chatbar.show_near(self)
        except Exception:
            pass

    def chat_say(self, text):
        """把用户这句话交给对话层：她回一句，需要时会顺手把事办了。

        规则命中的话是瞬时的；接上模型后要等一两秒，所以放后台线程，
        等太久就先冒一个「……」表示她在想。
        """
        if self.chatbar is not None:
            try:
                self.chatbar.close()
            except Exception:
                pass
        self._ask_seq = getattr(self, '_ask_seq', 0) + 1
        seq = self._ask_seq
        self._ask_pending = seq
        th = AskThread(self.chat, text, self)
        self._ask = th
        th.done.connect(lambda r, e: self._on_ask(seq, r, e))
        th.start()
        QTimer.singleShot(650, lambda: self._ask_still(seq))

    def _ask_still(self, seq):
        """650ms 还没回来，先给个「在想」的样子。"""
        if getattr(self, '_ask_pending', None) != seq:
            return
        try:
            self.set_expr('bored')
            self.say('……', frames=80)
        except Exception:
            pass

    def _on_ask(self, seq, reply, err):
        if getattr(self, '_ask_pending', None) != seq:
            return                      # 已经有更新的一句了，这条丢掉
        self._ask_pending = None
        reply = reply or ''
        if not reply:
            if err:
                reply = '……刚才走神了，再说一遍？'
            else:
                return
        show = reply
        if len(show) > 52:
            show = show[:51] + '…'
        emo = getattr(self.chat, 'last_expr', '') or ''
        if emo:
            try:
                self.set_expr(emo)
            except Exception:
                self._chat_expr(show)
        else:
            self._chat_expr(show)
        self.say(show, frames=max(110, min(320, 80 + len(show) * 6)))

    # 回复里没带情绪标记时，用关键词 + 标点兜个底
    _EXPR_HINTS = (
        (('哈哈', '嘿嘿', '太好', '不错', '厉害', '开心', '好玩'), 'happy'),
        (('哼', '烦', '讨厌', '生气', '闭嘴', '别吵'), 'angry'),
        (('抱歉', '对不起', '害羞', '喜欢', '谢谢', '夸奖'), 'blush'),
        (('！', '!', '真的', '居然', '什么', '不会吧'), 'surprised'),
        (('……', '算了', '随便', '无力', '无语'), 'speechless'),
        (('困', '睡', '累', '熬夜'), 'sleepy'),
        (('无聊', '没意思', '闲'), 'bored'),
    )

    def _chat_expr(self, text):
        """给回复配个表情，别让她一直面无表情地念。"""
        try:
            t = text or ''
            for keys, name in self._EXPR_HINTS:
                if any(k in t for k in keys):
                    self.set_expr(name)
                    return
            self.set_expr('normal')
        except Exception:
            pass

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.stop_actions()
            if self.action == 'sit':
                self.action = None
                self.pose = 'stand'
            if self.edge is not None:
                self.undock()
            self.dragging = True
            self.moved = False
            self.drag_offset = e.globalPos() - self.frameGeometry().topLeft()
            self.press_pos = e.globalPos()
            self.setCursor(Qt.ClosedHandCursor)
            self._grab_timer.start(GRAB_HOLD_MS)

    def mouseMoveEvent(self, e):
        if self.dragging:
            if (e.globalPos() - self.press_pos).manhattanLength() > 5:
                self.moved = True
            if self.grabbing:
                mx = e.globalPos().x()
                if self._last_mx is not None:
                    # sideways cursor speed pushes the pendulum
                    self.grab_drive += max(-5.0, min(5.0, (mx - self._last_mx) * 0.42))
                    self.grab_drive = max(-7.0, min(7.0, self.grab_drive))
                self._last_mx = mx
            self.move(e.globalPos() - self.drag_offset)

    def mouseReleaseEvent(self, e):
        if self.dragging:
            self.dragging = False
            self._grab_timer.stop()
            was_grabbing = self.grabbing
            self.grabbing = False
            if was_grabbing:                            # touchdown: squish then settle
                self.land_left = 10
                self.grab_ang = 0.0
                self.grab_vel = 0.0
                self.grab_drive = 0.0
                self._last_mx = None
            self.setCursor(Qt.OpenHandCursor)
            if not self.moved:
                self.open_chat()
            if self.moved:
                self.maybe_dock()
            if was_grabbing:
                self.expr_left = self._expr_gap()
            self.update()

    def mouseDoubleClickEvent(self, e):
        self.pet_head()

    def pet_head(self):
        self.undock()
        self.grabbing = False
        self.blink_active = False
        self.stop_actions()
        if self.action == 'sit':
            self.action = None
            self.pose = 'stand'
        self.set_expr('blush')
        # 脸红固定 3~8 秒（30 帧/秒）就退回去：脸红是摸头的即时反应，
        # 不该跟着"表情频率"那套长间隔走，否则一次摸头要红十几秒
        self.expr_left = random.randint(90, 240)
        self.say(random.choice(PET_LINES), frames=110)

    def contextMenuEvent(self, e):
        self.show_menu(e.globalPos())

    def closeEvent(self, e):
        e.ignore()
        self.hide()


_LOG_FH = None              # 崩溃日志句柄，正常退出时靠它补一行收尾
_CRASH_NOTE = ''            # 上次是不是带着异常走的，留给启动后的通知条


def _rotate_log(path, limit=1024 * 1024):
    """超过 1MB 就把旧日志挪成 .1，别让它一年一年地长下去。"""
    try:
        if os.path.exists(path) and os.path.getsize(path) > limit:
            bak = path + '.1'
            try:
                os.remove(bak)
            except OSError:
                pass
            os.replace(path, bak)
    except Exception:
        pass


def _last_crash_note(path):
    """上一次运行是不是带着异常走的：只看日志最后一段。"""
    try:
        if not os.path.exists(path):
            return ''
        with open(path, 'r', encoding='utf-8', errors='replace') as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            f.seek(max(0, size - 12000))
            tail = f.read()
    except Exception:
        return ''
    seg = tail.rsplit('===== 启动', 1)[-1]
    if '正常退出' in seg:
        return ''
    # 只认 Python 层的异常和真正的致命错误。Qt 在托盘/COM 场景偶尔抛
    # 0x8001010d（RPC_E_CANTCALLOUT_ININPUTSYNCCALL）这类无害的 SEH，
    # 写进日志但它并不代表程序崩过，别拿来吓人。
    for mark in ('--- 异常', '--- 线程', 'Fatal Python error'):
        if mark in seg:
            return '上次我摔了一下，已经把经过记在 ~/.yamada_pet_error.log 里了。'
    return ''


def _log_clean_exit():
    """正常关掉时补一行；下次启动看到它就知道不是摔的。"""
    try:
        if _LOG_FH is not None:
            _LOG_FH.write('\n===== 正常退出 %s =====\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
            _LOG_FH.flush()
    except Exception:
        pass


def _install_crash_log():
    """装一个能看见的崩溃出口。

    windowed 打包后没有控制台，PyQt5 碰到槽函数里的未捕获异常会直接 abort
    （0xC0000409），表现就是"桌宠突然不见了、什么提示都没有"。这里把
    excepthook 换掉：异常写进 ~/.yamada_pet_error.log，程序继续跑；
    faulthandler 顺带把真正的原生崩溃栈也记在同一份文件里。
    日志超过 1MB 自动轮转，上一次若是摔着退出的，启动后用通知条提一句。
    """
    import faulthandler
    import threading
    import traceback

    global _LOG_FH, _CRASH_NOTE

    path = os.path.join(os.path.expanduser('~'), '.yamada_pet_error.log')

    _CRASH_NOTE = _last_crash_note(path)        # 先看旧日志，再决定要不要轮转
    _rotate_log(path)

    fh = None
    try:
        fh = open(path, 'a', buffering=1, encoding='utf-8')
        fh.write('\n===== 启动 %s =====\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
        fh.flush()
        faulthandler.enable(fh)
    except Exception:
        fh = None
    _LOG_FH = fh

    def _hook(t, v, tb):
        try:
            if fh is not None:
                fh.write('\n--- 异常 %s ---\n' % time.strftime('%H:%M:%S'))
                fh.write(''.join(traceback.format_exception(t, v, tb)))
                fh.flush()
        except Exception:
            pass

    sys.excepthook = _hook

    def _thook(args):
        try:
            if fh is not None:
                fh.write('\n--- 线程 %s 异常 %s ---\n'
                         % (getattr(args.thread, 'name', '?'),
                            time.strftime('%H:%M:%S')))
                fh.write(''.join(traceback.format_exception(
                    args.exc_type, args.exc_value, args.exc_traceback)))
                fh.flush()
        except Exception:
            pass

    try:
        threading.excepthook = _thook
    except Exception:
        pass


def main():
    _install_crash_log()
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("YamadaPet")
    app.setWindowIcon(QIcon(res_path('tray.png')))   # title bars of memo / reminder cards
    app.aboutToQuit.connect(_log_clean_exit)
    pet = Pet()
    if _CRASH_NOTE:
        # 别一上来就弹，等她把桌面站好了再说一句
        QTimer.singleShot(2800, lambda: ui.Toast('山田凉', _CRASH_NOTE).show())
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()

