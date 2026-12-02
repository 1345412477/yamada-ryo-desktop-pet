#!/usr/bin/env bash
# 在 Mac 上打 .app 并压成可以直接发给别人的 zip。
# 用法：在项目根目录执行  bash mac/build_mac.sh
set -euo pipefail

cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"

echo "==> 1/5 建虚拟环境"
if [ ! -d .venv-mac ]; then
  "$PY" -m venv .venv-mac
fi
# shellcheck disable=SC1091
source .venv-mac/bin/activate

echo "==> 2/5 装依赖（PyQt5 / numpy / pillow / pyobjc-Quartz / pyinstaller）"
python -m pip install --upgrade pip wheel >/dev/null
python -m pip install -r mac/requirements-mac.txt

echo "==> 3/5 生成图标"
if [ -f pet_assets/tray.png ] && command -v sips >/dev/null && command -v iconutil >/dev/null; then
  rm -rf mac/app.iconset && mkdir -p mac/app.iconset
  for s in 16 32 128 256 512; do
    sips -z "$s" "$s" pet_assets/tray.png --out "mac/app.iconset/icon_${s}x${s}.png" >/dev/null 2>&1 || true
    sips -z "$((s*2))" "$((s*2))" pet_assets/tray.png --out "mac/app.iconset/icon_${s}x${s}@2x.png" >/dev/null 2>&1 || true
  done
  iconutil -c icns mac/app.iconset -o mac/app.icns 2>/dev/null || true
fi

echo "==> 4/5 PyInstaller 打包"
pyinstaller --noconfirm mac/YamadaPet_mac.spec

echo "==> 5/5 ad-hoc 签名并压包"
codesign --force --deep --sign - "dist/猫耳山田凉桌宠.app" 2>/dev/null || true
ditto -c -k --sequesterRsrc --keepParent "dist/猫耳山田凉桌宠.app" \
      "YamadaPet_猫耳山田凉桌宠_mac.zip"

echo
echo "完成："
echo "  dist/猫耳山田凉桌宠.app        ← 本机直接双击用"
echo "  YamadaPet_猫耳山田凉桌宠_mac.zip ← 发给别人的就是这个"
