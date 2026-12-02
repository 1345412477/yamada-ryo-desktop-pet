# -*- mode: python ; coding: utf-8 -*-

# 只留跑起来真正要用的东西：桌面关系/绘图/控件 + numpy + 可选的 sherpa 语音。
# 这些包在开发环境里装着，但运行时一行都没用到，不打进去能省下几十兆
# （cv2 126MB / scipy 103MB / vosk 52MB 都在 venv 里，如果让分析器摸到就会拖进来）。
EXCLUDES = [
    'cv2', 'scipy', 'vosk', 'matplotlib', 'pandas', 'IPython', 'jupyter',
    'tkinter', 'test', 'unittest', 'pydoc', 'pdb', 'doctest', 'lib2to3',
    'PyQt5.QtWebEngine', 'PyQt5.QtWebEngineCore', 'PyQt5.QtWebEngineWidgets',
    'PyQt5.QtQml', 'PyQt5.QtQuick', 'PyQt5.QtQuickWidgets', 'PyQt5.QtMultimedia',
    'PyQt5.QtMultimediaWidgets', 'PyQt5.QtBluetooth', 'PyQt5.QtNfc', 'PyQt5.QtSql',
    'PyQt5.QtTest', 'PyQt5.QtDesigner', 'PyQt5.QtHelp', 'PyQt5.QtXmlPatterns',
    'PyQt5.QtLocation', 'PyQt5.QtPositioning', 'PyQt5.QtSensors', 'PyQt5.QtSerialPort',
    'PyQt5.QtWebSockets', 'PyQt5.QtWebChannel', 'PyQt5.QtPrintSupport',
]

a = Analysis(
    ['desktop_pet.py'],
    pathex=[],
    binaries=[],
    datas=[('pet_assets', 'pet_assets')],
    hiddenimports=['pet_llm', 'pet_memory', 'pet_tools'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=EXCLUDES,
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

# 软件 OpenGL 后备库（opengl32sw.dll，20MB）只有真用 OpenGL 的程序才需要；
# 这只桌宠全靠 QPainter 光栅绘制，留在包里纯属白占地方。
# Qt Quick / QML / ANGLE 同理：界面全是 QWidget 自绘，一条 QML 都没有。
DROP_BIN = ('opengl32sw', 'qt5quick', 'qt5qml', 'd3dcompiler_47',
            'libegl', 'libglesv2')
a.binaries = [b for b in a.binaries
              if not any(k in b[0].lower() for k in DROP_BIN)]
# 素材备份目录（pet_assets\_orig）是给自己留的后路，不属于运行时资源；
# card_bg\src 是卡片背景的生成源图，_t_*.png 是排查用的对比图，同样只在开发时看。
import os as _os
a.datas = [d for d in a.datas
           if 'pet_assets\\_orig' not in d[0]
           and 'pet_assets\\card_bg\\src' not in d[0]
           and not _os.path.basename(d[0]).startswith('_t_')]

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
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['pet_assets/tray.ico'],
)
