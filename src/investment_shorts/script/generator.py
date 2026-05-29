"""台本生成。

provider:
  - "claude":   Anthropic API で生成
  - "template": データから決め打ちのテンプレートで生成（API不要）
  - "auto":     APIキーがあれば claude、無ければ template
Claude が失敗した場合も template にフォールバックする。
"""
from __future__ import annotations

import logging
from datetime import date

from ..config import Config
from ..data.market import Quote, top_movers
from ..data.news import Headline
from . import prompts
from .model import VideoScript

log = logging.getLogger(__name__)


def generate_script(
    cfg: Config,
    quotes: list[Quote],
    headlines: list[Headline],
    today: date | None = None,
) -> VideoScript:
    """設定とデータから台本を生成する。"""
    today = today or date.today()
    provider = cfg.script.get("provider", "auto")

    use_claude = provider == "claude" or (
        provider == "auto" and cfg.anthropic_api_key
    )

    script: VideoScript | None = None
    if use_claude:
        try:
            script = _generate_with_claude(cfg, quotes, headlines, today)
        except Exception as exc:
            log.warning("Claude台本生成に失敗、テンプレートに切替: %s", exc)

    if script is None:
        script = _generate_template(cfg, quotes, headlines, today)

    _ensure_metadata(cfg, script, today)
    return script


# --------------------------------------------------------------------------
# Claude
# --------------------------------------------------------------------------
def _generate_with_claude(
    cfg: Config, quotes: list[Quote], headlines: list[Headline], today: date
) -> VideoScript:
    import anthropic

    client = anthropic.Anthropic(api_key=cfg.anthropic_api_key)
    user_prompt = prompts.build_user_prompt(
        date_label=today.strftime("%Y年%m月%d日"),
        quotes_block=_quotes_block(quotes),
        news_block=_news_block(headlines),
        tone=cfg.script.get("tone", ""),
        max_chars=cfg.script.get("max_chars", 360),
    )
    message = client.messages.create(
        model=cfg.anthropic_model,
        max_tokens=1500,
        system=[
            {
                "type": "text",
                "text": prompts.SYSTEM_PROMPT,
                "cache_control": {"type": "ephemeral"},  # 固定指示はキャッシュ
            }
        ],
        messages=[{"role": "user", "content": user_prompt}],
    )
    text = "".join(
        block.text for block in message.content if getattr(block, "type", "") == "text"
    )
    return VideoScript.from_json(text)


# --------------------------------------------------------------------------
# テンプレート（APIなしフォールバック）
# --------------------------------------------------------------------------
def _generate_template(
    cfg: Config, quotes: list[Quote], headlines: list[Headline], today: date
) -> VideoScript:
    date_label = today.strftime("%-m月%-d日") if hasattr(today, "strftime") else ""
    movers = top_movers(quotes, cfg.market.get("top_movers", 3))

    bullets = [q.format_line() for q in movers] or ["本日の主要指標"]
    if headlines:
        bullets.append(f"注目: {_shorten(headlines[0].title, 14)}")

    hook = f"{date_label}の相場、要点だけ。"

    parts: list[str] = [hook]
    if movers:
        moves = "、".join(
            f"{q.label}は{_jp_direction(q)}{abs(q.change_pct):.1f}パーセント"
            for q in movers
        )
        parts.append(f"主要な動きはこちら。{moves}。")
    if headlines:
        parts.append(f"ニュースでは、{_shorten(headlines[0].title, 40)}が話題です。")
    parts.append("詳細は概要欄もチェックしてみてください。")
    narration = "".join(parts)

    return VideoScript(
        title="",  # _ensure_metadata で補完
        hook=hook,
        narration=narration,
        bullets=bullets[:5],
        description="",
        hashtags=[],
        disclaimer="",
    )


# --------------------------------------------------------------------------
# 共通整形
# --------------------------------------------------------------------------
def _ensure_metadata(cfg: Config, script: VideoScript, today: date) -> None:
    """タイトル・ハッシュタグ・免責・説明文の欠損を設定値で補完する。"""
    out = cfg.output
    date_label = today.strftime("%-m/%-d")

    if not script.title:
        headline = script.hook or "相場まとめ"
        script.title = out.get("title_template", "{headline}").format(
            date=date_label, headline=_shorten(headline, 18)
        )

    if not script.hashtags:
        script.hashtags = list(out.get("hashtags", []))

    disclaimer = cfg.script.get("disclaimer", "")
    script.disclaimer = script.disclaimer or disclaimer

    if not script.description:
        tags = " ".join(script.hashtags)
        script.description = f"{script.title}\n\n{disclaimer}\n\n{tags}".strip()
    elif disclaimer and disclaimer not in script.description:
        script.description = f"{script.description}\n\n{disclaimer}"


def _quotes_block(quotes: list[Quote]) -> str:
    return "\n".join(
        f"- {q.label}: {q.price} ({'+' if q.change_pct >= 0 else ''}{q.change_pct:.2f}%)"
        for q in quotes
    )


def _news_block(headlines: list[Headline]) -> str:
    return "\n".join(f"- {h.title}（{h.source}）" for h in headlines)


def _jp_direction(q: Quote) -> str:
    return {"up": "プラス", "down": "マイナス", "flat": "横ばいの"}[q.direction]


def _shorten(text: str, n: int) -> str:
    text = text.strip()
    return text if len(text) <= n else text[: n - 1] + "…"
