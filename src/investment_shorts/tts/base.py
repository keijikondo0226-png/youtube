"""TTS の共通インターフェースとエンジン選択。

優先順 (engine=auto): edge-tts -> gTTS -> 無音
いずれも mp3 を生成し、長さ(秒)を返す。
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger(__name__)


@dataclass
class TTSResult:
    audio_path: Path
    duration: float   # 秒
    engine: str


def synthesize(text: str, out_path: Path, cfg) -> TTSResult:
    """設定に従って text を音声化し out_path(mp3) に書き出す。"""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    engine = cfg.tts.get("engine", "auto")

    order: list[str]
    if engine == "auto":
        order = ["edge", "gtts", "silent"]
    else:
        order = [engine, "silent"]  # 明示指定でも最終的に無音で必ず生成

    last_error: Exception | None = None
    for name in order:
        try:
            return _run_engine(name, text, out_path, cfg)
        except Exception as exc:  # 次のエンジンへフォールバック
            last_error = exc
            log.warning("TTSエンジン %s 失敗: %s", name, exc)

    # ここに来ることは通常ない（silent が最後に必ず成功する）
    raise RuntimeError(f"全TTSエンジンが失敗しました: {last_error}")


def _run_engine(name: str, text: str, out_path: Path, cfg) -> TTSResult:
    if name == "edge":
        from .edge import synth_edge

        return synth_edge(text, out_path, cfg)
    if name == "gtts":
        from .gtts_engine import synth_gtts

        return synth_gtts(text, out_path, cfg)
    if name == "silent":
        from .silent import synth_silent

        return synth_silent(text, out_path, cfg)
    raise ValueError(f"未知のTTSエンジン: {name}")


def estimate_duration(text: str, chars_per_second: float = 6.5) -> float:
    """文字数からおおまかな読み上げ秒数を見積もる（無音/見積り用）。"""
    n = len(text.strip())
    return max(3.0, n / chars_per_second)
