"""縦型動画(9:16)の合成。

テキストは PIL で描画して ImageClip 化する（ImageMagick 不要）。
構成:
  - 背景: 素材画像 or 単色（上下にグラデーションの暗幕で可読性確保）
  - 上部:  タイトル / フック
  - 中央:  要点テロップ（bullets を順送り）
  - 下部:  ナレーション字幕（音声に同期）+ 免責
  - 音声:  ナレーション (+ BGM)
"""
from __future__ import annotations

import logging
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ..config import Config
from ..script.model import VideoScript
from .captions import assign_timings, split_text
from .fonts import find_font

log = logging.getLogger(__name__)


def _hex(color: str) -> tuple[int, int, int]:
    color = color.lstrip("#")
    return tuple(int(color[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore


def compose_video(
    cfg: Config,
    script: VideoScript,
    audio_path: Path,
    audio_duration: float,
    out_path: Path,
) -> Path:
    """台本・音声から完成動画(mp4)を書き出す。"""
    from moviepy.editor import (
        AudioFileClip,
        ColorClip,
        CompositeAudioClip,
        CompositeVideoClip,
        ImageClip,
        afx,
    )

    v = cfg.video
    W, H = int(v["width"]), int(v["height"])
    fps = int(v["fps"])
    duration = max(audio_duration, 3.0)

    font_path = find_font(v.get("font", ""))
    if not font_path:
        log.warning("日本語フォントが見つかりません。テロップが豆腐になる可能性があります。")

    clips = []

    # --- 背景 ---
    bg_clip = _build_background(cfg, W, H, duration, ImageClip, ColorClip)
    clips.append(bg_clip)

    # 可読性のための上下暗幕オーバーレイ
    scrim = ImageClip(_make_scrim(W, H)).set_duration(duration)
    clips.append(scrim)

    # --- 上部: タイトル ---
    title_img = _render_text_block(
        script.title or script.hook,
        width=W - 120,
        font_path=font_path,
        font_size=64,
        color=_hex(v["text_color"]),
        stroke=_hex(v["background_color"]),
        align="center",
    )
    clips.append(
        ImageClip(title_img).set_duration(duration).set_position(("center", 110))
    )

    # --- 中央: 要点テロップ（順送り）---
    clips.extend(
        _build_bullets(cfg, script, W, H, duration, font_path, ImageClip)
    )

    # --- 下部: ナレーション字幕（音声同期）---
    clips.extend(
        _build_captions(cfg, script, W, H, duration, font_path, ImageClip)
    )

    # --- 下端: 免責テロップ（常時）---
    if script.disclaimer:
        disc_img = _render_text_block(
            script.disclaimer,
            width=W - 120,
            font_path=font_path,
            font_size=30,
            color=(220, 220, 220),
            stroke=(0, 0, 0),
            align="center",
        )
        clips.append(
            ImageClip(disc_img).set_duration(duration).set_position(("center", H - 150))
        )

    video = CompositeVideoClip(clips, size=(W, H)).set_duration(duration)

    # --- 音声 ---
    narration = AudioFileClip(str(audio_path))
    audio_tracks = [narration]
    bgm = _load_bgm(cfg, duration, AudioFileClip, afx)
    if bgm is not None:
        audio_tracks.append(bgm)
    video = video.set_audio(
        CompositeAudioClip(audio_tracks) if len(audio_tracks) > 1 else narration
    )

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    video.write_videofile(
        str(out_path),
        fps=fps,
        codec="libx264",
        audio_codec="aac",
        preset="medium",
        threads=4,
        verbose=False,
        logger=None,
    )
    return out_path


# --------------------------------------------------------------------------
# 背景
# --------------------------------------------------------------------------
def _build_background(cfg, W, H, duration, ImageClip, ColorClip):
    v = cfg.video
    if v.get("use_background_assets", True):
        bg_dir = cfg.assets_dir / "backgrounds"
        imgs = []
        if bg_dir.exists():
            for ext in ("*.jpg", "*.jpeg", "*.png"):
                imgs.extend(bg_dir.glob(ext))
        if imgs:
            chosen = random.choice(imgs)
            try:
                img = _cover_resize(Image.open(chosen).convert("RGB"), W, H)
                return ImageClip(np.array(img)).set_duration(duration)
            except Exception as exc:
                log.warning("背景画像の読み込みに失敗 %s: %s", chosen, exc)
    return ColorClip(size=(W, H), color=_hex(v["background_color"])).set_duration(
        duration
    )


def _cover_resize(img: Image.Image, W: int, H: int) -> Image.Image:
    """アスペクト維持で W×H を覆うようにリサイズ＆中央クロップ。"""
    src_ratio = img.width / img.height
    dst_ratio = W / H
    if src_ratio > dst_ratio:
        new_h = H
        new_w = int(H * src_ratio)
    else:
        new_w = W
        new_h = int(W / src_ratio)
    img = img.resize((new_w, new_h), Image.LANCZOS)
    left = (new_w - W) // 2
    top = (new_h - H) // 2
    return img.crop((left, top, left + W, top + H))


def _make_scrim(W: int, H: int) -> np.ndarray:
    """上下を暗くするグラデーションのRGBAオーバーレイ。"""
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    top_zone = int(H * 0.30)
    bot_zone = int(H * 0.32)
    for y in range(top_zone):
        a = int(150 * (1 - y / top_zone))
        arr[y, :, 3] = a
    for i, y in enumerate(range(H - bot_zone, H)):
        a = int(170 * (i / bot_zone))
        arr[y, :, 3] = a
    return arr


# --------------------------------------------------------------------------
# テロップ要素
# --------------------------------------------------------------------------
def _build_bullets(cfg, script, W, H, duration, font_path, ImageClip):
    bullets = script.bullets[:5]
    if not bullets:
        return []
    clips = []
    per = duration / len(bullets)
    accent = _hex(cfg.video["accent_color"])
    text_color = _hex(cfg.video["text_color"])
    for i, b in enumerate(bullets):
        img = _render_text_block(
            "● " + b,
            width=W - 160,
            font_path=font_path,
            font_size=58,
            color=text_color if i % 2 else accent,
            stroke=(0, 0, 0),
            align="center",
        )
        clip = (
            ImageClip(img)
            .set_start(i * per)
            .set_duration(per)
            .set_position(("center", int(H * 0.40)))
        )
        clips.append(clip)
    return clips


def _build_captions(cfg, script, W, H, duration, font_path, ImageClip):
    segments = split_text(script.full_narration())
    timed = assign_timings(segments, duration)
    clips = []
    for seg in timed:
        img = _render_text_block(
            seg.text,
            width=W - 120,
            font_path=font_path,
            font_size=46,
            color=_hex(cfg.video["text_color"]),
            stroke=(0, 0, 0),
            align="center",
        )
        clip = (
            ImageClip(img)
            .set_start(seg.start)
            .set_duration(seg.duration)
            .set_position(("center", int(H * 0.72)))
        )
        clips.append(clip)
    return clips


# --------------------------------------------------------------------------
# BGM
# --------------------------------------------------------------------------
def _load_bgm(cfg, duration, AudioFileClip, afx):
    bgm_cfg = cfg.video.get("bgm", {})
    if not bgm_cfg.get("enabled", False):
        return None
    bgm_dir = cfg.assets_dir / "bgm"
    tracks = []
    if bgm_dir.exists():
        for ext in ("*.mp3", "*.m4a", "*.wav"):
            tracks.extend(bgm_dir.glob(ext))
    if not tracks:
        return None
    try:
        clip = AudioFileClip(str(random.choice(tracks)))
        clip = afx.audio_loop(clip, duration=duration)
        return clip.volumex(float(bgm_cfg.get("volume", 0.12)))
    except Exception as exc:
        log.warning("BGM読み込みに失敗: %s", exc)
        return None


# --------------------------------------------------------------------------
# PIL テキスト描画
# --------------------------------------------------------------------------
def _render_text_block(
    text: str,
    *,
    width: int,
    font_path: str,
    font_size: int,
    color: tuple[int, int, int],
    stroke: tuple[int, int, int],
    align: str = "center",
) -> np.ndarray:
    """折り返し済みテキストを RGBA 画像（numpy配列）として描画する。"""
    if font_path:
        font = ImageFont.truetype(font_path, font_size)
    else:
        font = ImageFont.load_default()

    lines = _wrap_to_width(text, font, width)
    line_h = int(font_size * 1.35)
    pad = 16
    img_h = line_h * len(lines) + pad * 2
    img = Image.new("RGBA", (width, img_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    stroke_w = max(2, font_size // 16)
    for i, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=font, stroke_width=stroke_w)
        line_w = bbox[2] - bbox[0]
        if align == "center":
            x = (width - line_w) // 2
        else:
            x = 0
        y = pad + i * line_h
        draw.text(
            (x, y),
            line,
            font=font,
            fill=color + (255,),
            stroke_width=stroke_w,
            stroke_fill=stroke + (255,),
        )
    return np.array(img)


def _wrap_to_width(text: str, font, max_width: int) -> list[str]:
    """指定幅に収まるよう文字単位で折り返す（日本語は単語境界が無いため）。"""
    lines: list[str] = []
    for paragraph in text.split("\n"):
        cur = ""
        for ch in paragraph:
            test = cur + ch
            w = font.getlength(test) if hasattr(font, "getlength") else font.getsize(test)[0]
            if w <= max_width or not cur:
                cur = test
            else:
                lines.append(cur)
                cur = ch
        lines.append(cur)
    return lines or [""]
