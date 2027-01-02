"""Lazy movie poster URL fetcher with local JSON caching.

Works out of the box with no API key required by combining:
1. Optional TMDB API (if `TMDB_API_KEY` env var is set)
2. Optional OMDb API (if `OMDB_API_KEY` env var is set)
3. IMDb's public suggestion endpoint (exact + fuzzy + same-year regional alias)
4. Stremio Cinemeta catalog API as a fallback for missing IMDb artwork

Poster URLs are cached in `data/poster_cache.json` so raw datasets and
`model.joblib` remain untouched.
"""

from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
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
FUZZY_TITLE_THRESHOLD = 0.85

_HEADERS = {"User-Agent": "Mozilla/5.0"}
_ALLOWED_IMDB_QIDS = {"movie", "tvmovie", "short", "tvspecial", "video", ""}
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


def _parse_year_int(value: object) -> int | None:
    if isinstance(value, int):
        return value
    text = str(value or "").strip()
    match = re.search(r"\b(19|20)\d{2}\b", text)
    return int(match.group(0)) if match else None


def _title_variants(title: str) -> list[str]:
    """Generate clean search variants (raw, stripped parentheticals, before colon)."""
    raw = title.strip()
    variants = [raw]

    no_parens = re.sub(r"\([^)]*\)", "", raw).strip()
    if no_parens and no_parens.lower() != raw.lower():
        variants.append(no_parens)

    for base in list(variants):
        if ":" in base:
            prefix = base.split(":", 1)[0].strip()
            if len(prefix) >= 3 and prefix.lower() not in {v.lower() for v in variants}:
                variants.append(prefix)

    return variants


def _pick_best_candidate(
    candidates: list[dict[str, Any]],
    target_norm: str,
    target_year: int | None,
) -> str | None:
    """Rank candidates conservatively to maximize recall without wrong remakes.

    Priority:
    1. Exact normalized title + year within ±1
    2. Fuzzy normalized title (>= 0.85) + year within ±1
    3. #1 movie candidate returned by search API with exact same release year
       (catches official regional dubbed aliases like '10 Ka Dum' -> '10 Endrathukulla'
       and 'Ammoru Thalli' -> 'Mookuthi Amman')
    4. Exact normalized title (any year)
    """
    fuzzy_match: str | None = None
    exact_title_any_year: str | None = None

    for item in candidates:
        url = str(item.get("url", "")).strip()
        if not url:
            continue
        label_norm = _normalize_title(str(item.get("title", "")))
        item_year = item.get("year")
        year_close = (
            target_year is not None
            and isinstance(item_year, int)
            and abs(item_year - target_year) <= 1
        )

        if label_norm == target_norm:
            if year_close or target_year is None:
                return url
            if exact_title_any_year is None:
                exact_title_any_year = url
        elif year_close and fuzzy_match is None:
            ratio = SequenceMatcher(None, label_norm, target_norm).ratio()
            if ratio >= FUZZY_TITLE_THRESHOLD:
                fuzzy_match = url

    if fuzzy_match:
        return fuzzy_match

    # Exact-year alias fallback: only trust the top-ranked item from the search API
    if target_year is not None and candidates:
        first = candidates[0]
        first_url = str(first.get("url", "")).strip()
        first_year = first.get("year")
        first_is_movie = bool(first.get("is_movie", True))
        if first_url and first_is_movie and first_year == target_year:
            return first_url

    return exact_title_any_year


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
        target_year = _parse_year_int(year)
        candidates = [
            {
                "title": str(item.get("title", "")),
                "year": _parse_year_int(item.get("release_date", "")),
                "url": f"https://image.tmdb.org/t/p/w500{item['poster_path']}",
                "is_movie": True,
            }
            for item in results
            if item.get("poster_path")
        ]
        return _pick_best_candidate(candidates, target_norm, target_year), True
    except (requests.RequestException, ValueError):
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
    except (requests.RequestException, ValueError):
        return None, False


def _fetch_from_imdb(title: str, year: str) -> tuple[str | None, bool]:
    """Query IMDb's public suggestion endpoint (no API key needed)."""
    target_norm = _normalize_title(title)
    target_year = _parse_year_int(year)
    variants = _title_variants(title)

    queries: list[str] = []
    if year:
        queries.append(f"{variants[0]} {year}")
    queries.extend(variants)

    seen_queries: set[str] = set()
    any_success = False

    for raw_query in queries:
        query_key = raw_query.strip().lower()
        if not query_key or query_key in seen_queries:
            continue
        seen_queries.add(query_key)

        url = f"https://v3.sg.media-imdb.com/suggestion/x/{quote(query_key)}.json"
        try:
            resp = requests.get(url, headers=_HEADERS, timeout=REQUEST_TIMEOUT_SECONDS)
            if resp.status_code != 200:
                continue
            any_success = True
            items = resp.json().get("d", [])
        except (requests.RequestException, ValueError):
            continue

        candidates: list[dict[str, Any]] = []
        for item in items:
            qid = str(item.get("qid", "")).lower()
            if qid not in _ALLOWED_IMDB_QIDS:
                continue
            img_obj = item.get("i")
            img = img_obj.get("imageUrl") if isinstance(img_obj, dict) else None
            if not img:
                continue
            candidates.append(
                {
                    "title": str(item.get("l", "")),
                    "year": _parse_year_int(item.get("y")),
                    "url": _resize_imdb_image(str(img)),
                    "is_movie": qid in ("movie", "tvmovie", "short"),
                }
            )

        best = _pick_best_candidate(candidates, target_norm, target_year)
        if best:
            return best, True

    return None, any_success


def _is_valid_image_url(url: str) -> bool:
    """Confirm a candidate poster URL actually resolves to an image (not 404)."""
    try:
        resp = requests.head(url, headers=_HEADERS, timeout=3, allow_redirects=True)
        content_type = resp.headers.get("content-type", "").lower()
        return resp.status_code == 200 and content_type.startswith("image/")
    except requests.RequestException:
        return False


def _fetch_from_cinemeta(title: str, year: str) -> tuple[str | None, bool]:
    """Query Stremio's public Cinemeta catalog endpoint (no API key needed)."""
    target_norm = _normalize_title(title)
    target_year = _parse_year_int(year)
    any_success = False

    for variant in _title_variants(title):
        url = f"https://v3-cinemeta.strem.io/catalog/movie/top/search={quote(variant)}.json"
        try:
            resp = requests.get(url, headers=_HEADERS, timeout=REQUEST_TIMEOUT_SECONDS)
            if resp.status_code != 200:
                continue
            any_success = True
            metas = resp.json().get("metas", [])
        except (requests.RequestException, ValueError):
            continue

        candidates = [
            {
                "title": str(meta.get("name", "")),
                "year": _parse_year_int(meta.get("releaseInfo")),
                "url": str(meta.get("poster", "")).strip(),
                "is_movie": True,
            }
            for meta in metas
            if meta.get("poster")
        ]
        best = _pick_best_candidate(candidates, target_norm, target_year)
        if best and _is_valid_image_url(best):
            return best, True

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

    if not poster_url:
        poster_url, ok = _fetch_from_cinemeta(cleaned_title, resolved_year)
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
