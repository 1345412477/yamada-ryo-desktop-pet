#!/usr/bin/env bash
# 不打包，直接从源码跑（第一次会自己装依赖，约 100MB 下载）。
# 用法：双击本文件；或在终端里  bash 启动_Mac.command
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -x .venv-run/bin/python ]; then
  echo "第一次运行：准备 Python 环境（需要联网，约 1-3 分钟）"
  python3 -m venv .venv-run
  .venv-run/bin/python -m pip install --upgrade pip wheel >/dev/null
  .venv-run/bin/python -m pip install -r mac/requirements-mac.txt
fi

exec .venv-run/bin/python desktop_pet.py
