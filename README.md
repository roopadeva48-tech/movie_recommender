<img width="1457" height="877" alt="image" src="https://github.com/user-attachments/assets/a0253a5d-ed92-4aba-a120-fecd8775865c" />﻿# Smart Movie Recommender

A fast, end-to-end **content-based movie recommendation system** powered by **TF-IDF Vectorization + Cosine Similarity**, served through a **FastAPI** backend and an interactive **Streamlit** dashboard.

---


## Problem Statement

With thousands of movies available, users often struggle to discover titles similar to a movie they already enjoy. Traditional collaborative-filtering recommenders depend on user accounts, ratings, and watch history—which are unavailable for new users (the cold-start problem) and add unnecessary complexity for a lightweight, instant-discovery tool. Meanwhile, continuous prediction models like Linear Regression are poorly suited for ranking textual similarity between movies.

## Solution

We built a lightweight, cold-start-friendly **content-based recommender** that works purely from movie metadata (`title`, `genres`, and `overview`) in the **TMDB 5000 Movie Dataset**:

1. **Data Cleaning (`clean_data.py`):** Extracts the required columns, parses JSON/Python-literal genre lists into plain space-separated text, strips whitespace, removes empty and duplicate titles, and caps the dataset at 5,000 rows (`data/clean_movies.csv`).
2. **Feature Engineering & Model Training (`train_model.py`):** Combines each movie's metadata with **2× weight on genres**:
   ```python
   df["text"] = (df["genres"] + " ") * 2 + df["overview"]
   ```
   Fits `TfidfVectorizer(stop_words="english", max_features=5000, ngram_range=(1, 2))` (5,000 combined unigrams and bigrams), computes the pairwise **Cosine Similarity** matrix, and saves `{"df": df, "sim": sim}` to `model.joblib`.
3. **Backend API (`api.py`):** Loads `model.joblib` once at startup and exposes two FastAPI endpoints:
   - `GET /titles` for unique, sorted movie titles (dropdown autocomplete).
   - `GET /recommend` for case-insensitive, whitespace-trimmed lookup returning the top similar movies (excluding the queried movie itself) with `match_score` as a `0–100` percentage rounded to 1 decimal place.
4. **Interactive Frontend (`dashboard.py`):** A Streamlit web app with a cached, searchable `st.selectbox` dropdown (preventing typos during live demos) and bordered recommendation cards displaying rank, title, genres, plot overview, and match percentage via `st.metric`, with graceful `st.error` handling if the API is unreachable.
5. **Demo Fallback:** FastAPI's built-in Swagger UI (`http://127.0.0.1:8000/docs`) works independently as a backup demo interface.

---

## Demo & Video Explanation

> **Coming soon:** A short walkthrough video explaining the problem, architecture, and live demo will be attached here.

- **Video link:** https://youtu.be/CVM5uLkbwL0 

---

## Project Structure

```text
movie-recommender/
├── data/
│   ├── movies.csv           # Raw dataset downloaded from Kaggle (TMDB 5000) — add locally
│   └── clean_movies.csv     # Output from clean_data.py (~5,000 cleaned rows)
├── clean_data.py            # Step 2: Parses JSON genres, cleans nulls/duplicates
├── train_model.py           # Step 3: Fits TF-IDF + Cosine Similarity, saves model.joblib
├── test_model.py            # Step 4: CLI sanity test script
├── model.joblib             # Saved {"df": df, "sim": sim} (~200 MB; gitignored)
├── api.py                   # Step 5: FastAPI backend (GET /titles, GET /recommend)
├── dashboard.py             # Step 6: Streamlit frontend with searchable dropdown
├── requirements.txt         # Python libraries to install
├── .gitignore               # Prevents pushing model.joblib, caches, and venvs to GitHub
├── PRD.md                   # Product Requirements Document
└── README.md                # Project overview, structure, and run instructions
```

---

## Tech Stack & Environment

- **Python:** 3.10–3.12 recommended (3.11 or 3.12 preferred; Python 3.14 is not recommended until all dependencies publish wheels)
- **Data & ML:** `pandas`, `numpy`, `scikit-learn`, `joblib`
- **Backend API:** `fastapi`, `uvicorn`
- **Frontend UI:** `streamlit`, `requests`
- **Dataset:** TMDB 5000 Movie Dataset (`data/movies.csv` with at least `title`, `genres`, and `overview`)

---

## Setup & Run Instructions (PowerShell)

1. **Add the dataset:** Place the TMDB 5000 CSV at `data/movies.csv`.
2. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```
3. **Run the data, training, and test pipeline:**
   ```powershell
   python clean_data.py
   python train_model.py
   python test_model.py
   ```
   > **Note:** `model.joblib` (~200 MB) is excluded via `.gitignore` and must be generated locally with `python train_model.py`.
4. **Start the FastAPI backend (Terminal 1):**
   ```powershell
   uvicorn api:app --reload
   ```
   > **Startup note:** Loading `model.joblib` into memory takes several seconds when the API starts—this is expected and not a crash.
   - Swagger UI (demo fallback): `http://127.0.0.1:8000/docs`
5. **Start the Streamlit frontend (Terminal 2):**
   ```powershell
   streamlit run dashboard.py
   ```

---

## API Reference

### `GET /titles`
Returns a sorted list of all unique available movie titles.

```json
{
  "titles": ["Avatar", "Inception", "The Dark Knight"]
}
```

### `GET /recommend`
**Query parameters:**
- `title` *(str, required)* — Case-insensitive, whitespace-trimmed movie title lookup.
- `top_n` *(int, optional, default `5`)* — Number of recommendations to return (**1 to 20** inclusive).

**`200 OK`:**
```json
{
  "movie": "The Dark Knight",
  "recommendations": [
    {
      "title": "The Dark Knight Rises",
      "genres": "Action Crime Drama Thriller",
      "overview": "...",
      "match_score": 48.2
    }
  ]
}
```
- `match_score` is returned as a **percentage (`0`–`100`) rounded to 1 decimal place**; the dashboard displays it directly with a `%` suffix.
- **`404 Not Found`:** `{"detail": "Movie not found"}`
- **`422 Unprocessable Entity`:** Returned when `top_n` is outside `1–20`.

---

## Verification (`test_model.py`)

`test_model.py` validates the following pass criteria (printing `PASS`/`FAIL` and exiting non-zero on failure):
1. `recommend("The Dark Knight")` returns exactly 5 titles, none equal to the input movie.
2. An unknown title (e.g., `"asdfgh"`) returns a not-found result without crashing.
3. `top_n=0` and `top_n=21` are rejected by the API with HTTP `422`.

---

## Team Split

| Member | Ownership |
|---|---|
| **Member A** | `clean_data.py`, `train_model.py`, `test_model.py` |
| **Member B** | `api.py` |
| **Member C** | `dashboard.py`, demo script & slides |

## Out of Scope

- Collaborative filtering, user accounts, or watch history
- Neural network or LLM fine-tuning
- Cloud deployment or CI/CD pipelines
- External poster API fetching (optional post-integration stretch goal)
