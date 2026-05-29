"""設定の読み込み。

config/config.yaml をベースに、環境変数（.env）を重ねる。
すべての項目にデフォルトがあるため、ファイルが無くても動作する。
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

try:  # .env は任意
    from dotenv import load_dotenv

    load_dotenv()
except Exception:  # pragma: no cover - dotenv未導入でも動く
    pass


# リポジトリルート（このファイルから2つ上）
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = ROOT / "config" / "config.yaml"

DEFAULT_MODEL = "claude-sonnet-4-6"


def _deep_merge(base: dict, override: dict) -> dict:
    """override を base に再帰マージした新しい辞書を返す。"""
    out = dict(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = value
    return out


# config.yaml が読めない/欠損項目があるときの保険となる最小デフォルト
_DEFAULTS: dict[str, Any] = {
    "video": {
        "width": 1080,
        "height": 1920,
        "fps": 30,
        "target_seconds": 45,
        "background_color": "#0B1F33",
        "accent_color": "#39C0ED",
        "text_color": "#FFFFFF",
        "font": "",
        "use_background_assets": True,
        "bgm": {"enabled": True, "volume": 0.12},
    },
    "market": {"symbols": [], "top_movers": 3},
    "news": {"enabled": True, "max_headlines": 5, "feeds": []},
    "script": {
        "provider": "auto",
        "model": "",
        "tone": "落ち着いた解説調。",
        "max_chars": 360,
        "disclaimer": "※本動画は情報提供であり投資助言ではありません。",
    },
    "tts": {
        "engine": "auto",
        "edge_voice": "ja-JP-NanamiNeural",
        "rate": "+8%",
        "gtts_lang": "ja",
    },
    "output": {
        "dir": "output",
        "title_template": "【{date}の相場】{headline}",
        "hashtags": ["#投資", "#shorts"],
    },
}


@dataclass
class Config:
    """マージ済みの設定を保持する薄いラッパ。"""

    data: dict[str, Any] = field(default_factory=dict)
    root: Path = ROOT

    # --- セクションアクセサ ---
    @property
    def video(self) -> dict[str, Any]:
        return self.data["video"]

    @property
    def market(self) -> dict[str, Any]:
        return self.data["market"]

    @property
    def news(self) -> dict[str, Any]:
        return self.data["news"]

    @property
    def script(self) -> dict[str, Any]:
        return self.data["script"]

    @property
    def tts(self) -> dict[str, Any]:
        return self.data["tts"]

    @property
    def output(self) -> dict[str, Any]:
        return self.data["output"]

    # --- 環境変数由来の値 ---
    @property
    def anthropic_api_key(self) -> str | None:
        return os.environ.get("ANTHROPIC_API_KEY") or None

    @property
    def anthropic_model(self) -> str:
        # 優先順: config.script.model -> ANTHROPIC_MODEL -> 既定
        return (
            self.script.get("model")
            or os.environ.get("ANTHROPIC_MODEL")
            or DEFAULT_MODEL
        )

    @property
    def output_dir(self) -> Path:
        return self.root / self.output.get("dir", "output")

    @property
    def assets_dir(self) -> Path:
        return self.root / "assets"


def load_config(path: str | Path | None = None) -> Config:
    """設定を読み込んで Config を返す。

    path 未指定なら config/config.yaml を使用。ファイルが無ければデフォルトのみ。
    """
    cfg_path = Path(path) if path else DEFAULT_CONFIG_PATH
    file_data: dict[str, Any] = {}
    if cfg_path.exists():
        with open(cfg_path, encoding="utf-8") as f:
            file_data = yaml.safe_load(f) or {}
    merged = _deep_merge(_DEFAULTS, file_data)
    return Config(data=merged)
