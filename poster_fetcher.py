"""Lazy movie poster URL fetcher with local JSON caching.

Works out of the box using IMDb's public suggestion endpoint (no API key
required) and automatically prefers TMDB or OMDb if `TMDB_API_KEY` or
`OMDB_API_KEY` environment variables are configured.

Poster URLs are cached in `data/poster_cache.json` so raw datasets and
`model.joblib` remain untouched.
"""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import threading
from typing import Any
from urllib.parse import quote

import pandas as pd
import requests

CACHE_PATH = Path("data/poster_cache.json")
HOTSTAR_PATH = Path("data/hotstar.csv")
REQUEST_TIMEOUT_SECONDS = 5
MAX_WORKERS = 5

_HEADERS = {"User-Agent": "Mozilla/5.0"}
_cache_lock = threading.Lock()
_year_map_cache: dict[str, str] | None = None


def _normalize_title(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def _clean_year(value: object) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    if text.endswith(".0") and text[:-2].isdigit():
        text = text[:-2]
    return text if text.isdigit() and len(text) == 4 else ""


def _load_year_map() -> dict[str, str]:
    """Build a lowercase-title -> release-year map from data/hotstar.csv."""
    global _year_map_cache
    if _year_map_cache is not None:
        return _year_map_cache

    year_map: dict[str, str] = {}
    if HOTSTAR_PATH.is_file():
        try:
            df = pd.read_csv(HOTSTAR_PATH)
            if "type" in df.columns:
                df = df[df["type"].fillna("").astype(str).str.strip().str.casefold() == "movie"]
            if "title" in df.columns and "year" in df.columns:
                for raw_title, raw_year in zip(df["title"], df["year"]):
                    key = str(raw_title).strip().lower()
                    year = _clean_year(raw_year)
                    if key and year and key not in year_map:
                        year_map[key] = year
        except (OSError, ValueError):
            pass

    _year_map_cache = year_map
    return year_map


def _load_cache() -> dict[str, str]:
    if not CACHE_PATH.is_file():
        return {}
    try:
        data = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return {str(k): v for k, v in data.items() if isinstance(v, str)}
    except (OSError, ValueError):
        pass
    return {}


def _save_cache(cache: dict[str, str]) -> None:
    try:
        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        CACHE_PATH.write_text(
            json.dumps(cache, indent=2, ensure_ascii=False, sort_keys=True),
            encoding="utf-8",
        )
    except OSError:
        pass


def _resize_imdb_image(url: str, width: int = 500) -> str:
    """Request a resized IMDb poster URL for faster loading in Streamlit cards."""
    if "._V1_" in url:
        return re.sub(r"\._V1_.*\.jpg$", f"._V1_UX{width}_.jpg", url)
    return url


def _fetch_from_tmdb(title: str, year: str, api_key: str) -> tuple[str | None, bool]:
    params: dict[str, Any] = {"api_key": api_key, "query": title}
    if year:
        params["year"] = year
    try:
        resp = requests.get(
            "https://api.themoviedb.org/3/search/movie",
            params=params,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        if resp.status_code != 200:
            return None, False
        results = resp.json().get("results", [])
        target_norm = _normalize_title(title)
        for item in results:
            poster_path = item.get("poster_path")
            item_norm = _normalize_title(str(item.get("title", "")))
            if poster_path and item_norm == target_norm:
                return f"https://image.tmdb.org/t/p/w500{poster_path}", True
        if results and results[0].get("poster_path"):
            return f"https://image.tmdb.org/t/p/w500{results[0]['poster_path']}", True
        return None, True
    except requests.RequestException:
        return None, False


def _fetch_from_omdb(title: str, year: str, api_key: str) -> tuple[str | None, bool]:
    params: dict[str, Any] = {"apikey": api_key, "t": title, "type": "movie"}
    if year:
        params["y"] = year
    try:
        resp = requests.get(
            "https://www.omdbapi.com/",
            params=params,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        if resp.status_code != 200:
            return None, False
        data = resp.json()
        poster = str(data.get("Poster", "")).strip()
        if poster and poster != "N/A":
            return poster, True
        return None, True
    except requests.RequestException:
        return None, False


def _fetch_from_imdb(title: str, year: str) -> tuple[str | None, bool]:
    """Query IMDb's public suggestion endpoint (no API key needed)."""
    target_norm = _normalize_title(title)
    target_year = int(year) if year.isdigit() else None
    queries = [f"{title} {year}".strip(), title.strip()] if year else [title.strip()]
    seen_queries: set[str] = set()
    any_success = False

    for raw_query in queries:
        query_key = raw_query.lower()
        if not query_key or query_key in seen_queries:
            continue
        seen_queries.add(query_key)

        encoded = quote(query_key)
        url = f"https://v3.sg.media-imdb.com/suggestion/x/{encoded}.json"
        try:
            resp = requests.get(url, headers=_HEADERS, timeout=REQUEST_TIMEOUT_SECONDS)
            if resp.status_code != 200:
                continue
            any_success = True
            items = resp.json().get("d", [])
        except (requests.RequestException, ValueError):
            continue

        exact_title_match: str | None = None
        for item in items:
            qid = str(item.get("qid", "")).lower()
            if qid not in ("movie", "tvmovie", "short", "tvspecial", "video", ""):
                continue
            img = item.get("i", {}).get("imageUrl") if isinstance(item.get("i"), dict) else None
            if not img:
                continue
            label_norm = _normalize_title(str(item.get("l", "")))
            if label_norm != target_norm:
                continue

            item_year = item.get("y")
            if target_year is not None and isinstance(item_year, int):
                if abs(item_year - target_year) <= 1:
                    return _resize_imdb_image(str(img)), True
            elif target_year is None:
                return _resize_imdb_image(str(img)), True

            if exact_title_match is None:
                exact_title_match = _resize_imdb_image(str(img))

        if exact_title_match:
            return exact_title_match, True

    return None, any_success


def fetch_poster_url(title: str, year: str = "") -> str:
    """Return a poster URL for a movie title (or empty string if unavailable)."""
    cleaned_title = title.strip()
    if not cleaned_title:
        return ""

    resolved_year = _clean_year(year) or _load_year_map().get(cleaned_title.lower(), "")
    cache_key = f"{cleaned_title.lower()}|{resolved_year}"

    with _cache_lock:
        cache = _load_cache()
        if cache_key in cache:
            return cache[cache_key]

    poster_url: str | None = None
    definitive = False

    tmdb_key = os.getenv("TMDB_API_KEY", "").strip()
    if tmdb_key:
        poster_url, definitive = _fetch_from_tmdb(cleaned_title, resolved_year, tmdb_key)

    omdb_key = os.getenv("OMDB_API_KEY", "").strip()
    if not poster_url and omdb_key:
        poster_url, ok = _fetch_from_omdb(cleaned_title, resolved_year, omdb_key)
        definitive = definitive or ok

    if not poster_url:
        poster_url, ok = _fetch_from_imdb(cleaned_title, resolved_year)
        definitive = definitive or ok

    final_url = poster_url or ""
    if definitive:
        with _cache_lock:
            cache = _load_cache()
            cache[cache_key] = final_url
            _save_cache(cache)

    return final_url


def attach_posters(movies: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Fetch poster URLs in parallel and return updated recommendation dicts."""
    if not movies:
        return movies

    def _enrich(movie: dict[str, Any]) -> dict[str, Any]:
        existing = str(movie.get("poster_url", "")).strip()
        if existing:
            return movie
        url = fetch_poster_url(str(movie.get("title", "")), str(movie.get("year", "")))
        return {**movie, "poster_url": url}

    workers = min(MAX_WORKERS, len(movies))
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(_enrich, movies))
