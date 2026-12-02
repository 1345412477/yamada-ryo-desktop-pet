# -*- mode: python ; coding: utf-8 -*-
"""macOS 用的 PyInstaller 配置：出 .app（菜单栏应用，不在 Dock 里占位置）。

用法（项目根目录下执行）：
    pyinstaller --noconfirm mac/YamadaPet_mac.spec
"""
import os

ROOT = os.path.dirname(os.path.abspath(SPECPATH))
SCRIPT = os.path.join(ROOT, 'desktop_pet.py')
ICON = os.path.join(ROOT, 'mac', 'app.icns')
ICON = ICON if os.path.exists(ICON) else None

a = Analysis(
    [SCRIPT],
    pathex=[ROOT],
    binaries=[],
    datas=[(os.path.join(ROOT, 'pet_assets'), 'pet_assets')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'PyQt5.QtWebEngineWidgets', 'PyQt5.QtQuick'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='YamadaPet',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=ICON,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name='YamadaPet',
)

app = BUNDLE(
    coll,
    name='猫耳山田凉桌宠.app',
    icon=ICON,
    bundle_identifier='com.workbuddy.yamada.pet',
    info_plist={
        'CFBundleName': '猫耳山田凉桌宠',
        'CFBundleDisplayName': '猫耳山田凉桌宠',
        'NSHighResolutionCapable': True,
        'LSMinimumSystemVersion': '11.0',
        'LSUIElement': True,          # 只做菜单栏/托盘应用，不占 Dock
    },
)
