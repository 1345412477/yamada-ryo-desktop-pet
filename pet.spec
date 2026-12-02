# -*- mode: python ; coding: utf-8 -*-
"""Lean one-file build for the Yamada Ryo desk pet.

The pet paints everything with QPainter, so the Qt Quick / QML stack, the ANGLE
GLES shims and the 20 MB software OpenGL renderer are dead weight. Dropping them
shrinks the archive from ~70 MB to ~55 MB, which means less to unpack into %TEMP%
at every launch — the exact step that used to fail on a nearly full system drive.
"""

import os

ROOT = r'C:\Users\Lenovo\WorkBuddy\2026-11-19-09-50-35'

# binaries never touched at runtime by a pure QPainter widget app
DROP = (
    'opengl32sw.dll',
    'qt5quick.dll',
    'qt5qml.dll',
    'qt5qmlmodels.dll',
    'qt5network.dll',
    'd3dcompiler_47.dll',
    'libglesv2.dll',
    'libegl.dll',
)

a = Analysis(
    [os.path.join(ROOT, 'desktop_pet.py')],
    pathex=[ROOT],
    binaries=[],
    datas=[(os.path.join(ROOT, 'pet_assets'), 'pet_assets')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

# keep only the binaries we actually need
kept, dropped = [], []
for entry in a.binaries:
    name = entry[0].lower()
    if any(key in name for key in DROP):
        dropped.append(entry[0])
    else:
        kept.append(entry)
a.binaries = kept
print('[build] dropped %d unused binaries:' % len(dropped))
for d in dropped:
    print('   -', d)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='YamadaPet_猫耳山田凉桌宠',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    icon=os.path.join(ROOT, 'pet_assets', 'tray.ico'),
)
