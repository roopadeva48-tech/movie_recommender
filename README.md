<<<<<<< HEAD
# Smart Movie Recommender
=======
<img width="1457" height="877" alt="image" src="https://github.com/user-attachments/assets/a0253a5d-ed92-4aba-a120-fecd8775865c" />﻿# Smart Movie Recommender
>>>>>>> f250319024d1b8ea02621454b641fc38d1b04028

A fast, end-to-end **content-based movie recommendation system** powered by **Hybrid Feature-Weighted TF-IDF + Cosine Similarity**, served via **FastAPI** and an interactive **Streamlit** dashboard with live poster fetching.

---

## Problem Statement

With thousands of movies available, picking what to watch next is time-consuming. Collaborative filtering depends on user accounts, ratings, and watch history—which aren't available for new users (the **cold-start problem**) and add unnecessary overhead for an instant-discovery app. Meanwhile, continuous regression models like Linear Regression aren't suited for ranking textual similarity between movies.

## Solution

We built a lightweight, cold-start-friendly **content-based recommender** trained on real movie metadata (**4,445 Hotstar movies** enriched with **director/actor metadata from 328 Tamil movie records**):

1. **Data Cleaning (`clean_data.py`):** Standardizes column names, filters Hotstar to movies only, normalizes text, removes empty and case-insensitive duplicate titles, and writes `data/clean_movies.csv` (`4,445` rows) and `data/clean_tamil_movies.csv` (`328` rows).
2. **Feature Engineering & Model Training (`train_model.py`):**
   - Enriches **66 overlapping Tamil titles** with normalized atomic `director` and `actor` tokens (e.g., `"Sundar C"` → `"sundarc"`).
   - Cleans text (lowercasing + punctuation removal) and prepends `title` so sequels rank together.
   - Separates text similarity from exact genre similarity so 1-word genres (like `Drama`, 34% of the dataset) don't drown out short ~25-word plots:
     ```text
     final_score = 0.70 × text_similarity + 0.30 × genre_similarity
     ```
   - Fits `TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True, min_df=2, max_df=0.8)` (`10,074` text features) and saves `{"df": df, "sim": sim}` to `model.joblib` (~151.5 MB, gitignored).
3. **Backend API (`api.py`):** Loads `model.joblib` once at startup and serves:
   - `GET /titles` — sorted list of all `4,445` unique movie titles.
   - `GET /recommend?title=...&top_n=5` — case-insensitive, whitespace-trimmed lookup that explicitly excludes the queried movie itself (even on `100%` similarity ties) and returns `match_score` as a `0–100` percentage rounded to 1 decimal place.
4. **Interactive Frontend (`dashboard.py`):** Streamlit app with a clean search-first landing view (no movie cards shown before asking for a recommendation), searchable `st.selectbox`, auto-advancing hero carousel, clickable movie detail view, and standalone local fallback for Streamlit Cloud if the FastAPI backend isn't running.
5. **Lazy Poster Fetching (`poster_fetcher.py`):** Fetches movie posters **in parallel right after clicking Recommend** using IMDb's public suggestion endpoint (zero API key needed) with a Stremio Cinemeta fallback (verified via `HEAD` requests to avoid broken `404` links), optional `TMDB_API_KEY` / `OMDB_API_KEY` support, and persistent caching in `data/poster_cache.json`.
6. **Demo Fallback:** FastAPI's Swagger UI (`http://127.0.0.1:8000/docs`) works independently as a backup demo interface.

---

## Demo & Video Explanation

Watch the walkthrough explaining the problem, architecture, evaluation results, and live demo:

<<<<<<< HEAD
[![Watch the Smart Movie Recommender Demo](https://img.youtube.com/vi/CVM5uLkbwL0/maxresdefault.jpg)](https://youtu.be/CVM5uLkbwL0)

**[Watch on YouTube](https://youtu.be/CVM5uLkbwL0)**

---

## Model Evaluation (`evaluate_model.py`)

Evaluated across **500 sampled movies (Top-5)** — unsupervised content-based recommenders don't have ground-truth click logs, so we report standard ranking proxy metrics:

| Metric | Baseline Model | Upgraded Model | Change |
|---|---:|---:|---:|
| **Genre Precision@5** | `78.2%` | **`99.3%`** | `+21.1 pts` |
| **Avg Match Score** | `28.9%` | **`40.1%`** | `+11.2 pts` |
| **Catalog Coverage** | `38.9%` (`1,731 / 4,445`) | **`41.0%` (`1,822 / 4,445`)** | `+91 movies` |
| **Text Vocabulary** | `5,000` | **`10,074`** | `+5,074 terms` |

> **Honest note:** Because `genre_similarity` carries `0.30` weight, `Genre Precision@5` naturally rises near 100%—it confirms on-genre consistency while the `0.70` text similarity drives ranking within each genre (for example, `Maari 2` now ranks **`Maari`** #1 at `57.1%` instead of #2 at `24.7%`).
=======
- **Video link:** https://youtu.be/CVM5uLkbwL0 
>>>>>>> f250319024d1b8ea02621454b641fc38d1b04028

---

## Project Structure

```text
movie-recommender/
├── assets/
│   └── stickers/            # Side cinema sticker PNGs used by dashboard.py
├── data/
│   ├── hotstar.csv          # Raw Hotstar dataset (6,874 rows)
│   ├── Tamil_movies_dataset.csv  # Raw Tamil movies metadata (329 rows)
│   ├── clean_movies.csv     # Cleaned movie subset (4,445 rows)
│   ├── clean_tamil_movies.csv    # Cleaned Tamil director/actor metadata (328 rows)
│   └── poster_cache.json    # Cached poster URLs (created automatically on first search)
├── clean_data.py            # Cleans and standardizes raw CSV datasets
├── train_model.py           # Hybrid TF-IDF + Cosine Similarity training -> model.joblib
├── evaluate_model.py        # Computes Genre Precision@5, Avg Match Score, and Coverage
├── test_model.py            # API & recommendation sanity test suite
├── poster_fetcher.py        # Parallel lazy poster fetcher with JSON cache
├── model.joblib             # Serialized {"df": df, "sim": sim} (~151.5 MB; gitignored)
├── api.py                   # FastAPI backend (GET /titles, GET /recommend)
├── dashboard.py             # Streamlit frontend (search, carousel, grid, details view)
├── requirements.txt         # Python dependencies
├── .gitignore               # Ignores model.joblib, caches, .venv/, .vscode/, pyrefly.toml
├── PRD.md                   # Product Requirements Document
└── README.md                # Project overview, benchmarks, structure, and run guide
```

---

## Tech Stack

- **Language:** Python 3.10+ (tested on Python 3.14.3 on Windows/PowerShell)
- **Data & ML:** `pandas`, `numpy`, `scikit-learn`, `joblib`
- **Backend API:** `fastapi`, `uvicorn`
- **Frontend UI:** `streamlit`, `requests`
- **Poster Lookup (optional env vars):** IMDb suggestion API + Cinemeta (no key required); optional `TMDB_API_KEY` or `OMDB_API_KEY`

---

## Setup & Run Instructions (PowerShell)

1. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```
   > **Note for `test_model.py`:** Newer Starlette versions (`1.11+`) require `httpx2` for `TestClient`:
   > ```powershell
   > pip install httpx2
   > ```

2. **Prepare data, train, evaluate, and test:**
   ```powershell
   python clean_data.py
   python train_model.py
   python evaluate_model.py
   python test_model.py
   ```
   > **Note:** `model.joblib` (~151.5 MB) is excluded via `.gitignore` and must be generated locally with `python train_model.py`.

3. **Start the FastAPI backend (Terminal 1):**
   ```powershell
   uvicorn api:app --reload
   ```
   > **Startup note:** Loading `model.joblib` takes several seconds on startup—this is expected. Remember to restart `uvicorn` after retraining `model.joblib`.
   - Swagger UI (demo fallback): `http://127.0.0.1:8000/docs`

4. **Start the Streamlit frontend (Terminal 2):**
   ```powershell
   streamlit run dashboard.py
   ```

*(Optional)* Set a TMDB or OMDb key before launching Streamlit for even higher regional poster coverage:
```powershell
$env:TMDB_API_KEY = "your_tmdb_key"
```

---

## API Reference

### `GET /titles`
Returns a sorted list of all unique available movie titles (`4,445` movies).

```json
{
  "titles": ["10 Ka Dum", "Butterfly", "Goal", "Maari 2", "..."]
}
```

### `GET /recommend`
**Query parameters:**
- `title` *(str, required)* — Case-insensitive, whitespace-trimmed title lookup.
- `top_n` *(int, optional, default `5`)* — Number of recommendations (**1 to 20** inclusive).

**`200 OK`:**
```json
{
  "movie": "Maari 2",
  "recommendations": [
    {
      "title": "Maari",
      "genres": "Action",
      "overview": "...",
      "match_score": 57.1
    }
  ]
}
```
- `match_score` is returned as a **percentage (`0–100`) rounded to 1 decimal place**; the dashboard displays it directly with `%`.
- **`404 Not Found`:** `{"detail": "Movie not found"}`
- **`422 Unprocessable Entity`:** Returned when `top_n` is outside `1–20`.

---

## Verification (`test_model.py`)

`test_model.py` validates:
1. `"Goal"` returns exactly 5 distinct recommendations excluding itself.
2. Case-insensitive lookup (`"traffic"`) resolves cleanly to `"Traffic"`.
3. Unknown title (`"asdfgh"`) returns HTTP `404` (`"Movie not found"`).
4. Out-of-range `top_n` (`0` and `21`) returns HTTP `422`.

---

## Team Split

| Member | Ownership |
|---|---|
| **Member A** | `clean_data.py`, `train_model.py`, `evaluate_model.py`, `test_model.py` |
| **Member B** | `api.py` |
| **Member C** | `dashboard.py`, `poster_fetcher.py`, demo script & slides |

## Out of Scope

- Collaborative filtering, user accounts, or watch history
- Neural network or LLM fine-tuning
- CI/CD pipelines or external databases
