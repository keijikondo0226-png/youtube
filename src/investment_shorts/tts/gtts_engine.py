"""gTTS による音声合成（フォールバック）。"""
from __future__ import annotations

from pathlib import Path

from .base import TTSResult
from .util import audio_duration


def synth_gtts(text: str, out_path: Path, cfg) -> TTSResult:
    from gtts import gTTS  # 無ければ ImportError -> 上位でフォールバック

    lang = cfg.tts.get("gtts_lang", "ja")
    gTTS(text=text, lang=lang).save(str(out_path))

    if not out_path.exists() or out_path.stat().st_size == 0:
        raise RuntimeError("gTTS が音声を生成しませんでした。")

    return TTSResult(audio_path=out_path, duration=audio_duration(out_path), engine="gtts")
