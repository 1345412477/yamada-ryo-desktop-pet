# -*- coding: utf-8 -*-
"""pet_tools —— 桌宠能替用户干的本地活

两件事：

· 找文件  在桌面 / 文档 / 下载 / 项目目录里按名字找，按修改时间排
· 清垃圾  只扫已知缓存目录（临时文件、缩略图、pip/npm、浏览器缓存、回收站），
          先报账再删，绝不动系统文件，也绝不自动删

两条铁律：
1. 删除必须先列清单、等用户点头；
2. 只删白名单目录里的内容，路径不在白名单里一律拒绝执行。
"""

import ctypes
import os
import re
import tempfile
import time

# ------------------------------------------------------------------ 找文件 --
DEFAULT_ROOTS = []


def _default_roots():
    home = os.path.expanduser('~')
    cands = [
        os.path.join(home, 'Desktop'), os.path.join(home, 'Documents'),
        os.path.join(home, 'Downloads'),
        'E:\\WorkBuddy', 'D:\\WorkBuddy',
        'E:\\', 'D:\\',
    ]
    out = []
    for p in cands:
        if not p or not os.path.isdir(p):
            continue
        # 已经被前面的目录盖住了（比如选了 E:\ 又选了 E:\WorkBuddy），跳过
        np = os.path.normcase(p).rstrip('\\')
        if any(np.startswith(os.path.normcase(o).rstrip('\\') + '\\') for o in out):
            continue
        out = [o for o in out
               if not os.path.normcase(o).rstrip('\\').startswith(np + '\\')]
        out.append(p)
    return out


_SKIP_DIR = {'$recycle.bin', 'system volume information', 'node_modules', '.git',
             'appdata', 'windows', 'program files', 'program files (x86)',
             '__pycache__', '.venv', 'venv', 'dist', 'build', '.idea', '.vscode'}


def find_files(keyword, roots=None, limit=10, max_depth=4, timeout=6.0,
               recent_only=False):
    """按文件名找。keyword 为空就按最近修改排。

    返回 {'items': [...], 'scanned': n, 'cut': bool}
    """
    kw = (keyword or '').strip().lower()
    kws = [w for w in re.split(r'[\s,，、]+', kw) if w]
    roots = roots or _default_roots()
    t0 = time.monotonic()
    strong = []
    weak = []
    scanned = 0
    cut = False

    for root in roots:
        base_depth = root.rstrip('\\').count('\\')
        stack = [(root, 0)]
        while stack:
            if time.monotonic() - t0 > timeout:
                cut = True
                break
            d, depth = stack.pop()
            try:
                it = os.scandir(d)
            except Exception:
                continue
            with it:
                for e in it:
                    scanned += 1
                    try:
                        if e.is_dir(follow_symlinks=False):
                            nm = e.name.lower()
                            if depth < max_depth and nm not in _SKIP_DIR \
                                    and not nm.startswith('.'):
                                stack.append((e.path, depth + 1))
                            continue
                        if not e.is_file(follow_symlinks=False):
                            continue
                    except Exception:
                        continue
                    name = e.name
                    rec = None
                    if kws:
                        low = name.lower()
                        n_hit = sum(1 for w in kws if w in low)
                        if not n_hit:
                            continue
                    try:
                        st = e.stat()
                    except Exception:
                        continue
                    rec = {'name': name, 'path': e.path,
                           'mtime': st.st_mtime, 'size': st.st_size}
                    if kws and n_hit < len(kws):
                        weak.append(rec)
                    else:
                        strong.append(rec)
            if cut:
                break
        if cut:
            break

    hits = strong if strong else weak
    hits.sort(key=lambda h: -h['mtime'])
    if recent_only:
        hits = hits[:limit]
    return {'items': hits[:limit], 'scanned': scanned, 'cut': cut,
            'more': max(0, len(hits) - limit)}


def human_size(n):
    n = float(n or 0)
    for u in ('B', 'KB', 'MB', 'GB', 'TB'):
        if n < 1024 or u == 'TB':
            return ('%.0f %s' % (n, u)) if u in ('B', 'KB') else ('%.1f %s' % (n, u))
        n /= 1024.0
    return '0 B'


# ------------------------------------------------------------------ 清垃圾 --
class _SHQUERYRBINFO(ctypes.Structure):
    _fields_ = [('cbSize', ctypes.c_ulong),
                ('i64Size', ctypes.c_longlong),
                ('i64NumItems', ctypes.c_longlong)]


def recycle_stats():
    """回收站大小（字节）和文件数。"""
    try:
        info = _SHQUERYRBINFO()
        info.cbSize = ctypes.sizeof(info)
        hr = ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info))
        if hr != 0:
            return 0, 0
        return int(info.i64Size or 0), int(info.i64NumItems or 0)
    except Exception:
        return 0, 0


def empty_recycle():
    try:
        # 0x1 不弹确认 / 0x2 不弹进度 / 0x4 不弹声音
        hr = ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x1 | 0x2 | 0x4)
        return hr in (0, -2147418113) or hr == 0x8000FFFF
    except Exception:
        return False


def _dir_size(path, timeout=3.0):
    """目录总大小和文件数，超时就用已算的。"""
    t0 = time.monotonic()
    size = 0
    n = 0
    stack = [path]
    while stack:
        if time.monotonic() - t0 > timeout:
            break
        d = stack.pop()
        try:
            it = os.scandir(d)
        except Exception:
            continue
        with it:
            for e in it:
                try:
                    if e.is_dir(follow_symlinks=False):
                        stack.append(e.path)
                    elif e.is_file(follow_symlinks=False):
                        size += e.stat().st_size
                        n += 1
                except Exception:
                    pass
    return size, n


def clean_targets():
    """白名单。key 用于对话里指代，path 必须真实存在才列出来。"""
    la = os.environ.get('LOCALAPPDATA', '')
    ad = os.environ.get('APPDATA', '')
    t = []
    t.append({'key': 'temp_user', 'name': '用户临时文件',
              'path': tempfile.gettempdir(), 'admin': False})
    t.append({'key': 'temp_win', 'name': 'Windows 临时文件',
              'path': r'C:\Windows\Temp', 'admin': True})
    t.append({'key': 'crash', 'name': '程序崩溃转储',
              'path': os.path.join(la, 'CrashDumps'), 'admin': False})
    t.append({'key': 'thumb', 'name': '缩略图缓存',
              'path': os.path.join(la, 'Microsoft', 'Windows', 'Explorer'), 'admin': False,
              'glob': 'thumbcache_*.db'})
    t.append({'key': 'pip', 'name': 'pip 下载缓存',
              'path': os.path.join(la, 'pip', 'Cache'), 'admin': False})
    t.append({'key': 'npm', 'name': 'npm 缓存',
              'path': os.path.join(la, 'npm-cache'), 'admin': False})
    t.append({'key': 'chrome', 'name': 'Chrome 缓存',
              'path': os.path.join(la, 'Google', 'Chrome', 'User Data', 'Default', 'Cache', 'Cache_Data'),
              'admin': False})
    t.append({'key': 'edge', 'name': 'Edge 缓存',
              'path': os.path.join(la, 'Microsoft', 'Edge', 'User Data', 'Default', 'Cache', 'Cache_Data'),
              'admin': False})
    t.append({'key': 'wu', 'name': 'Windows 更新缓存',
              'path': r'C:\Windows\SoftwareDistribution\Download', 'admin': True})
    out = []
    for it in t:
        p = it['path']
        if p and os.path.isdir(p):
            out.append(it)
    return out


def scan(timeout_each=1.6):
    """扫一遍白名单，返回 [{'key','name','path','size','files','admin'}]，只读不删。"""
    rows = []
    for it in clean_targets():
        if it.get('glob'):
            size, n = 0, 0
            try:
                for name in os.listdir(it['path']):
                    if not re.match(it['glob'].replace('*', '.*'), name):
                        continue
                    p = os.path.join(it['path'], name)
                    try:
                        size += os.path.getsize(p)
                        n += 1
                    except Exception:
                        pass
            except Exception:
                pass
        else:
            size, n = _dir_size(it['path'], timeout=timeout_each)
        if size <= 0:
            continue
        rows.append({'key': it['key'], 'name': it['name'], 'path': it['path'],
                     'size': size, 'files': n, 'admin': bool(it.get('admin'))})
    # 回收站单独一问：清空不可恢复，不能混在默认清理里
    try:
        sz, num = recycle_stats()
        if sz > 0:
            rows.append({'key': 'recycle', 'name': '回收站', 'path': '',
                         'size': sz, 'files': num, 'admin': False})
    except Exception:
        pass
    rows.sort(key=lambda r: -r['size'])
    return rows


def _guard(path):
    """只允许删白名单目录里面的东西。"""
    wp = os.path.normcase(os.path.abspath(path)).rstrip('\\')
    for it in clean_targets():
        base = os.path.normcase(os.path.abspath(it['path'])).rstrip('\\')
        if wp == base:
            return True
    return False


_KEEP_NAMES = {'petenv', 'venv', '.venv', 'env', '_mei', 'pip-build-env'}


def _skip_name(name):
    """临时目录里有些东西不能碰：onefile 解压目录、开发用的 venv、系统保留。"""
    low = name.lower()
    if low.startswith('_mei'):
        return True
    if low in _KEEP_NAMES:
        return True
    if low in ('system temp', 'systemtemp'):
        return True
    return False


def clean(keys=None, timeout=20.0, min_age_hours=24.0):
    """删白名单目录里的内容（保留目录本身）。返回 (释放字节, 删掉个数, 失败数)。

    只删 24 小时没动过的东西：正在跑的程序手里的临时文件都是新的，不碰。
    回收站不在这里处理，它有自己的开关；_MEI 解压目录和 venv 永远跳过。
    """
    keys = set(keys or [])
    cutoff = time.time() - float(min_age_hours or 0) * 3600.0
    freed = 0
    ok_n = 0
    bad_n = 0
    t0 = time.monotonic()
    for it in clean_targets():
        if keys and it['key'] not in keys:
            continue
        base = it['path']
        if not _guard(base):
            continue
        if time.monotonic() - t0 > timeout:
            break
        glob = it.get('glob')
        try:
            names = os.listdir(base)
        except Exception:
            continue
        for name in names:
            if time.monotonic() - t0 > timeout:
                break
            p = os.path.join(base, name)
            if _skip_name(name):
                continue
            if glob and not re.match(glob.replace('*', '.*'), name):
                continue
            if glob and not os.path.isfile(p):
                continue
            try:
                if os.path.getmtime(p) > cutoff:
                    continue
            except Exception:
                continue
            try:
                if os.path.isdir(p) and not os.path.islink(p):
                    # 逐层删，删不掉的（正在用）跳过
                    for sub in _walk_files(p):
                        try:
                            sz = os.path.getsize(sub)
                            os.remove(sub)
                            freed += sz
                            ok_n += 1
                        except Exception:
                            bad_n += 1
                    _rm_empty_dirs(p)
                else:
                    sz = os.path.getsize(p)
                    os.remove(p)
                    freed += sz
                    ok_n += 1
            except Exception:
                bad_n += 1
    return freed, ok_n, bad_n


def _walk_files(root):
    out = []
    stack = [root]
    while stack:
        d = stack.pop()
        try:
            it = os.scandir(d)
        except Exception:
            continue
        with it:
            for e in it:
                try:
                    if e.is_dir(follow_symlinks=False):
                        stack.append(e.path)
                    elif e.is_file(follow_symlinks=False):
                        out.append(e.path)
                except Exception:
                    pass
    return out


def _rm_empty_dirs(root):
    """自底向上删空目录，非空的留。"""
    dirs = []
    for cur, subs, files in os.walk(root, topdown=False):
        dirs.append(cur)
    for d in dirs:
        try:
            os.rmdir(d)
        except Exception:
            pass


def c_drive_free():
    """C 盘可用/总量，给话说得具体点。注意 shutil 返回的是 (总, 已用, 剩)。"""
    try:
        import shutil
        total, used, free = shutil.disk_usage('C:\\')
        return {'total': total, 'free': free, 'used': used,
                'pct': used * 100.0 / total if total else 0}
    except Exception:
        return None


# ------------------------------------------------------------------ 打开位置 --
def reveal(path):
    """在资源管理器里选中这个文件。"""
    try:
        import subprocess
        p = os.path.abspath(path)
        if os.path.isdir(p):
            os.startfile(p)          # noqa: S606
        else:
            subprocess.Popen(['explorer', '/select,', p])
        return True
    except Exception:
        return False
