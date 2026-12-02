"""Daily US + India trend aggregator from RSS feeds and Hacker News."""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from typing import Any

import feedparser
import httpx

from .history import PublishHistory


@dataclass
class TrendCandidate:
    title: str
    summary: str
    source: str
    region: str
    url: str
    score: float


def _clean_text(raw: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _score_candidate(title: str, summary: str, region: str, keywords: list[str], base: float = 1.0) -> float:
    haystack = f"{title} {summary}".lower()
    kw_hits = sum(1 for kw in keywords if re.search(rf"\b{re.escape(kw.lower())}\b", haystack))
    # Cross-market boost when a story connects US/global tech/money with Indian professionals
    cross_market_bonus = 0.0
    if any(w in haystack for w in ("india", "bengaluru", "indian", "global")) and any(
        w in haystack for w in ("us", "silicon valley", "ai", "google", "openai", "nvidia", "microsoft", "apple")
    ):
        cross_market_bonus = 2.5
    region_bonus = 0.6 if region in ("US", "GLOBAL") else 0.4
    return base + kw_hits * 1.4 + cross_market_bonus + region_bonus


def _fetch_rss_candidates(feeds: list[dict[str, Any]], keywords: list[str]) -> list[TrendCandidate]:
    results: list[TrendCandidate] = []
    headers = {"User-Agent": "TechMoneyPulseBot/1.0 (+https://github.com)"}
    with httpx.Client(timeout=12.0, follow_redirects=True, headers=headers) as client:
        for feed_cfg in feeds:
            try:
                resp = client.get(feed_cfg["url"])
                resp.raise_for_status()
                parsed = feedparser.parse(resp.text)
                for idx, entry in enumerate(parsed.entries[:10]):
                    title = _clean_text(entry.get("title", ""))
                    if len(title) < 12:
                        continue
                    summary = _clean_text(entry.get("summary", entry.get("description", "")))[:450]
                    url = entry.get("link", "")
                    recency_base = max(0.5, 2.0 - idx * 0.12)
                    score = _score_candidate(
                        title, summary, feed_cfg.get("region", "GLOBAL"), keywords, base=recency_base
                    )
                    results.append(
                        TrendCandidate(
                            title=title,
                            summary=summary,
                            source=feed_cfg["name"],
                            region=feed_cfg.get("region", "GLOBAL"),
                            url=url,
                            score=score,
                        )
                    )
            except Exception as exc:
                print(f"[trends] Skipping feed '{feed_cfg.get('name')}': {exc}")
    return results


def _fetch_hacker_news(limit: int, keywords: list[str]) -> list[TrendCandidate]:
    if limit <= 0:
        return []
    results: list[TrendCandidate] = []
    try:
        with httpx.Client(timeout=10.0) as client:
            ids = client.get("https://hacker-news.firebaseio.com/v0/topstories.json").json()[:limit]
            for story_id in ids:
                item = client.get(f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json").json()
                if not item or item.get("type") != "story":
                    continue
                title = _clean_text(item.get("title", ""))
                if len(title) < 14:
                    continue
                points = item.get("score", 0)
                base = 1.5 + min(2.5, points / 200.0)
                score = _score_candidate(title, "", "GLOBAL", keywords, base=base)
                results.append(
                    TrendCandidate(
                        title=title,
                        summary=f"Trending on Hacker News with {points} points.",
                        source="Hacker News",
                        region="GLOBAL",
                        url=item.get("url", f"https://news.ycombinator.com/item?id={story_id}"),
                        score=score,
                    )
                )
    except Exception as exc:
        print(f"[trends] Skipping Hacker News: {exc}")
    return results


def fetch_daily_trends(cfg: dict[str, Any], history: PublishHistory) -> list[TrendCandidate]:
    """Fetch, score, deduplicate, and rank today's US + India tech/money trends."""
    tcfg = cfg["trends"]
    keywords: list[str] = tcfg.get("priority_keywords", [])
    lookback = int(tcfg.get("lookback_days_dedupe", 45))

    candidates = _fetch_rss_candidates(tcfg.get("rss_feeds", []), keywords)
    candidates.extend(_fetch_hacker_news(int(tcfg.get("hacker_news_top", 10)), keywords))

    seen_titles: set[str] = set()
    unique: list[TrendCandidate] = []
    for cand in sorted(candidates, key=lambda c: c.score, reverse=True):
        key = re.sub(r"[^a-z0-9]+", "", cand.title.lower())[:50]
        if key in seen_titles:
            continue
        if history.is_recent_duplicate(cand.title, lookback_days=lookback):
            continue
        seen_titles.add(key)
        unique.append(cand)
        if len(unique) >= int(tcfg.get("max_candidates", 25)):
            break

    return unique
