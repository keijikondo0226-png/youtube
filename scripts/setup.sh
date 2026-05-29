#!/usr/bin/env bash
# 開発/実行環境のセットアップ。
set -euo pipefail
cd "$(dirname "$0")/.."

# ffmpeg チェック
if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "⚠️  ffmpeg が見つかりません。先にインストールしてください:" >&2
  echo "    Ubuntu/Debian: sudo apt install ffmpeg fonts-noto-cjk" >&2
  echo "    macOS:         brew install ffmpeg" >&2
  exit 1
fi

# venv + 依存
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt pytest

# .env 雛形
[ -f .env ] || cp .env.example .env

echo "✅ セットアップ完了。"
echo "   実行: PYTHONPATH=src .venv/bin/python -m investment_shorts.main run"
echo "   テスト: .venv/bin/python -m pytest -q"
