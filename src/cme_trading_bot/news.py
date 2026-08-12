"""Headline news for the currently selected contract.

Free by default (Yahoo Finance RSS, no signup). If NEWSAPI_KEY is set in .env,
NewsAPI's /everything endpoint is used first for broader keyword coverage and
Yahoo RSS is still used as a fallback if that call fails.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from xml.etree import ElementTree

import requests

from . import config

logger = logging.getLogger(__name__)

_TIMEOUT = 8


@dataclass
class Headline:
    title: str
    source: str
    published: str


def _fetch_yahoo_rss(yahoo_ticker: str) -> list[Headline]:
    url = f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={yahoo_ticker}&region=US&lang=en-US"
    resp = requests.get(url, timeout=_TIMEOUT, headers={"User-Agent": "Mozilla/5.0"})
    resp.raise_for_status()
    root = ElementTree.fromstring(resp.content)
    items = root.findall(".//item")[:8]
    return [
        Headline(
            title=(item.findtext("title") or "").strip(),
            source="Yahoo Finance",
            published=(item.findtext("pubDate") or "").strip(),
        )
        for item in items
        if item.findtext("title")
    ]


def _fetch_yahoo_general_rss() -> list[Headline]:
    url = "https://finance.yahoo.com/news/rssindex"
    resp = requests.get(url, timeout=_TIMEOUT, headers={"User-Agent": "Mozilla/5.0"})
    resp.raise_for_status()
    root = ElementTree.fromstring(resp.content)
    items = root.findall(".//item")[:8]
    return [
        Headline(
            title=(item.findtext("title") or "").strip(),
            source="Yahoo Finance (market)",
            published=(item.findtext("pubDate") or "").strip(),
        )
        for item in items
        if item.findtext("title")
    ]


def _fetch_newsapi(query: str) -> list[Headline]:
    resp = requests.get(
        "https://newsapi.org/v2/everything",
        params={
            "q": query,
            "sortBy": "publishedAt",
            "language": "en",
            "pageSize": 8,
            "apiKey": config.NEWSAPI_KEY,
        },
        timeout=_TIMEOUT,
    )
    resp.raise_for_status()
    data = resp.json()
    return [
        Headline(
            title=a.get("title", "").strip(),
            source=(a.get("source") or {}).get("name", "NewsAPI"),
            published=a.get("publishedAt", ""),
        )
        for a in data.get("articles", [])
        if a.get("title")
    ]


def fetch_headlines(spec: "config.ContractSpec") -> list[Headline]:
    """Best-effort headline fetch; returns an empty list rather than raising."""
    if config.NEWSAPI_KEY:
        try:
            headlines = _fetch_newsapi(spec.news_query)
            if headlines:
                return headlines
        except Exception as exc:  # noqa: BLE001
            logger.warning("NewsAPI fetch failed, falling back to Yahoo RSS: %s", exc)

    try:
        headlines = _fetch_yahoo_rss(spec.yahoo_ticker)
        if headlines:
            return headlines
    except Exception as exc:  # noqa: BLE001
        logger.warning("Yahoo symbol RSS failed: %s", exc)

    try:
        return _fetch_yahoo_general_rss()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Yahoo general RSS failed: %s", exc)
        return []
