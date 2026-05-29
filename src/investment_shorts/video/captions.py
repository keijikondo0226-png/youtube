"""ナレーションを字幕セグメントに分割し、タイミングを割り当てる。"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class CaptionSegment:
    text: str
    start: float       # 秒
    duration: float    # 秒


# 句点・読点・改行などを区切りとして扱う
_SPLIT_RE = re.compile(r"(?<=[。．！？\!\?])|\n+")


def split_text(text: str, max_chars: int = 24) -> list[str]:
    """読み上げ本文を短い字幕単位に分割する。

    まず句読点で大きく割り、長すぎる断片はさらに読点/長さで折る。
    """
    segments: list[str] = []
    for chunk in _SPLIT_RE.split(text):
        chunk = chunk.strip()
        if not chunk:
            continue
        segments.extend(_wrap(chunk, max_chars))
    return segments


def _wrap(chunk: str, max_chars: int) -> list[str]:
    if len(chunk) <= max_chars:
        return [chunk]
    # 読点優先で折る
    parts = re.split(r"(?<=[、，])", chunk)
    out: list[str] = []
    buf = ""
    for part in parts:
        if not part:
            continue
        if len(buf) + len(part) <= max_chars:
            buf += part
        else:
            if buf:
                out.append(buf)
            # part 自体が長い場合は強制分割
            while len(part) > max_chars:
                out.append(part[:max_chars])
                part = part[max_chars:]
            buf = part
    if buf:
        out.append(buf)
    return out


def assign_timings(
    segments: list[str], total_duration: float, min_seg: float = 1.0
) -> list[CaptionSegment]:
    """各字幕に、文字数比例で開始時刻と表示時間を割り当てる。"""
    if not segments:
        return []
    weights = [max(1, len(s)) for s in segments]
    total_w = sum(weights)
    out: list[CaptionSegment] = []
    t = 0.0
    for seg, w in zip(segments, weights):
        dur = max(min_seg, total_duration * w / total_w)
        out.append(CaptionSegment(text=seg, start=t, duration=dur))
        t += dur
    # 合計が total_duration を超えた場合は最後を切り詰める
    if out and t > total_duration:
        overflow = t - total_duration
        out[-1].duration = max(min_seg, out[-1].duration - overflow)
    return out
