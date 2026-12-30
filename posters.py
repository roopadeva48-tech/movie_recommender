"""Optional poster lookups. Run python posters.py Avatar 'Toy Story' with the API running."""
import csv
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock
from urllib.parse import quote

import requests

DATA = Path(__file__).resolve().parent / "data"
CACHE = DATA / "poster_cache.json"
LOCK = Lock()


@lru_cache(maxsize=1)
def movie_years():
    years = {}
    try:
        with (DATA / "hotstar.csv").open(encoding="utf-8-sig") as source:
            for row in csv.DictReader(source):
                if row.get("type") == "movie" and row["year"].isdigit():
                    # The cleaner keeps the first occurrence of each title.
                    years.setdefault(row["title"].strip().casefold(), row["year"])
    except (OSError, KeyError, csv.Error, UnicodeError):
        pass
    return years


def tmdb(title, year, key):
    params = {"api_key": key, "query": title, "year": year}
    response = requests.get("https://api.themoviedb.org/3/search/movie", params=params, timeout=3)
    response.raise_for_status()
    for movie in response.json()["results"]:
        names = (movie.get("title"), movie.get("original_title"))
        if not any(name and name.casefold() == title.casefold() for name in names):
            continue
        if year and not (movie.get("release_date") or "").startswith(year):
            continue
        if movie.get("poster_path"):
            return "https://image.tmdb.org/t/p/w342" + movie["poster_path"]
    return None


def wikipedia(title, year):
    title = re.sub(r"^.+ Toons: ", "", title)
    title = re.sub(r"(?<= )(The|And|Of|To|In|A)(?= )", lambda m: m[0].lower(), title)
    pages = [title, f"{title} (film)"]
    if year:
        pages.insert(1, f"{title} ({year} film)")
    for page in pages:
        slug = quote(page.replace(" ", "_"), safe="()")
        response = requests.get(
            "https://en.wikipedia.org/api/rest_v1/page/summary/" + slug,
            headers={"User-Agent": "SmartMovieRecommender/1.0 (https://github.com/roopadeva48-tech/movie_recommender)"},
            timeout=4,
        )
        if response.status_code == 404:
            continue
        response.raise_for_status()
        info = response.json()
        # Wikipedia may redirect a documentary or short to the parent film.
        canonical = re.sub(r" \([^()]*film\)$", "", info["title"])
        if canonical.casefold() != title.casefold():
            continue
        description = info.get("description", "").lower()
        if info["type"] != "standard" or "film" not in description:
            continue
        if year and year not in description and year not in info["title"]:
            continue
        url = info.get("thumbnail", {}).get("source")
        if url and url.startswith("https://upload.wikimedia.org/"):
            return url.split("?")[0]
    return None


def read_cache():
    try:
        data = json.loads(CACHE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def poster_urls(titles):
    key = os.getenv("TMDB_API_KEY", "").strip()
    provider = "tmdb" if key else "wiki"
    years = movie_years()
    entries = {}
    for title in titles:
        year = years.get(title.casefold())
        entries[f"{provider}:{title} ({year or '?'})"] = (title, year)

    def lookup(cache_key):
        title, year = entries[cache_key]
        try:
            return {cache_key: tmdb(title, year, key) if key else wikipedia(title, year)}
        except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError):
            return {}  # Retry temporary failures on the next click.

    cache = read_cache()
    missing = entries.keys() - cache.keys()
    if missing:
        updates = {}
        with ThreadPoolExecutor(max_workers=5 if key else 2) as pool:
            for result in pool.map(lookup, missing):
                updates.update(result)
        if updates:
            with LOCK:
                cache = read_cache()
                cache.update(updates)
                try:
                    with NamedTemporaryFile("w", dir=DATA, delete=False) as temp:
                        json.dump(cache, temp, indent=2, sort_keys=True, ensure_ascii=False)
                        temp.write("\n")
                    os.replace(temp.name, CACHE)
                except OSError:
                    pass  # Read-only deployments can still display this batch.
    return {title: cache.get(k) for k, (title, _) in entries.items()}


if __name__ == "__main__":
    for seed in sys.argv[1:] or ["Avatar", "Toy Story"]:
        response = requests.get("http://127.0.0.1:8000/recommend", params={"title": seed}, timeout=5)
        response.raise_for_status()
        urls = poster_urls([row["title"] for row in response.json()["recommendations"]])
        print(seed, sum(bool(url) for url in urls.values()), "posters found", list(urls))
