"""ニュース見出しの取得（RSS）。

見出しとリンクのみを使い、本文はそのまま転載しない（著作権・原作性に配慮）。
台本では見出しを「素材」として独自に要約・解説する。
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

log = logging.getLogger(__name__)


@dataclass
class Headline:
    title: str
    source: str
    link: str = ""


def fetch_headlines(feeds: list[str], max_headlines: int = 5) -> list[Headline]:
    """複数 RSS フィードから見出しを集約して返す。"""
    if not feeds:
        return []
    try:
        import feedparser
    except ImportError:
        log.warning("feedparser 未導入のためニュースをスキップします。")
        return []

    headlines: list[Headline] = []
    seen: set[str] = set()
    for url in feeds:
        try:
            parsed = feedparser.parse(url)
            source = _source_name(parsed, url)
            for entry in parsed.entries:
                title = (getattr(entry, "title", "") or "").strip()
                if not title or title in seen:
                    continue
                seen.add(title)
                headlines.append(
                    Headline(
                        title=title,
                        source=source,
                        link=getattr(entry, "link", "") or "",
                    )
                )
        except Exception as exc:  # 1フィードの失敗で全体を止めない
            log.warning("RSS取得に失敗 %s: %s", url, exc)
    return headlines[:max_headlines]


def _source_name(parsed, url: str) -> str:
    feed = getattr(parsed, "feed", None)
    if feed is not None:
        title = getattr(feed, "title", "")
        if title:
            return title
    return url
