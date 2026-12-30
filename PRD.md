# Product Requirements Document (PRD): Smart Movie Recommender

## 1. Project Overview
- **Goal:** Build a content-based movie recommendation system that accepts a movie title and returns the 5 most similar movies based on genres and plot descriptions.
- **Event Context:** 6-hour team hackathon/build event (3 team members). Priority is a clean, reliable, end-to-end working demo over complex infrastructure.
- **Core Algorithm:** **TF-IDF Vectorization + Cosine Similarity** (chosen over Linear Regression because this is a text-similarity ranking task, not continuous value prediction).

## 2. Tech Stack & Environment
- **Language:** Python 3.10–3.12 (recommended: 3.11 or 3.12). Python 3.14 is not recommended until all dependencies publish wheels for it. Confirm installs on every member's machine before the event.
- **Data Processing & ML:** `pandas`, `scikit-learn`, `joblib`, `numpy`
- **Backend API:** `fastapi`, `uvicorn`
- **Frontend UI:** `streamlit`, `requests`
- **Dataset:** TMDB 5000 Movie Dataset (`data/movies.csv`) containing at least `title`, `genres`, and `overview`.

### requirements.txt
```text
pandas>=2.0,<3.0
numpy>=1.24
scikit-learn>=1.3,<2.0
joblib>=1.3
fastapi>=0.100,<1.0
uvicorn>=0.23
streamlit>=1.28
requests>=2.31
```

## 3. Project Structure
```text
movie-recommender/
├── data/
│   ├── movies.csv           # Raw dataset (Kaggle TMDB 5000)
│   └── clean_movies.csv     # Cleaned subset (~5,000 rows)
├── clean_data.py            # Data cleaning & JSON genre parsing
├── train_model.py           # TF-IDF fitting & Cosine Similarity matrix generation
├── test_model.py            # CLI sanity check script
├── model.joblib             # Serialized {"df": df, "sim": sim} (~200 MB, gitignored)
├── api.py                   # FastAPI server
├── dashboard.py             # Streamlit frontend
├── requirements.txt         # Python dependencies
├── .gitignore               # Ignores model.joblib, __pycache__/, *.pyc, .venv/
├── PRD.md                   # This document
└── README.md                # Setup & run instructions
```

## 4. Functional Requirements

### 4.1 Data Pipeline (clean_data.py)
- Read `data/movies.csv`.
- Retain only `title`, `genres`, and `overview` columns; replace missing values (NaN) with empty strings.
- Parse JSON-formatted genres strings (e.g., `'[{"id": 28, "name": "Action"}]'`) into space-separated genre names (e.g., `"Action Sci-Fi"`). Fall back to raw text if parsing fails.
- Remove duplicate titles and empty title rows.
- Cap at ~5,000 rows (`head(5000)`), reset index, and save to `data/clean_movies.csv`.

### 4.2 Model Pipeline (train_model.py)
- Load `data/clean_movies.csv`.
- Construct a combined text feature giving genres 2x weight:
  ```python
  # Genres are repeated twice (2x weight) before being joined with the overview.
  # The trailing space inside the parentheses separates the repeated genre string from the next token.
  df["text"] = (df["genres"] + " ") * 2 + df["overview"]
  ```
- Fit `TfidfVectorizer(stop_words="english", max_features=5000, ngram_range=(1, 2))` on `df["text"]`. Note: `max_features` caps the total vocabulary **after** bigrams are included, so the vocabulary will contain up to 5,000 unigrams and bigrams combined, not 5,000 unigrams.
- Compute pairwise `cosine_similarity(matrix, matrix)`.
- Serialize `{"df": df, "sim": sim}` to `model.joblib` using `joblib.dump`.

### 4.3 Backend API (api.py)
- Load `model.joblib` once at startup into memory. Loading takes several seconds; this is expected and not a crash.

**Endpoint 1: `GET /titles`**
- Returns a sorted list of all available movie titles for dropdown autocomplete. Titles are unique because duplicates are removed in `clean_data.py`.
- Response (200 OK):
  ```json
  {
    "titles": ["Avatar", "Inception", "The Dark Knight"]
  }
  ```

**Endpoint 2: `GET /recommend`**
- Query parameters:
  - `title` (str, required): case-insensitive, whitespace-trimmed lookup on `df["title"]`.
  - `top_n` (int, optional, default `5`): must be between **1 and 20** inclusive. Values outside this range return `422 Unprocessable Entity` with a clear message.
- Excludes the queried movie itself (slice `[1 : top_n + 1]` after sorting by similarity).
- **Score format (decided):** `match_score` is returned as a **percentage from 0 to 100**, rounded to one decimal place (e.g., `48.2`). The API does the conversion; the dashboard displays the value as-is with a `%` suffix and does not multiply again.
- Response (200 OK):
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
- Error (404 Not Found): `{"detail": "Movie not found"}`
- Error (422 Unprocessable Entity): returned when `top_n` is outside 1–20.

## 4.4 Frontend Dashboard (dashboard.py)
- Connects to the FastAPI backend at `http://127.0.0.1:8000`.
- Uses `@st.cache_data` to fetch and cache `/titles`.
- Displays a searchable `st.selectbox` dropdown to avoid typo errors during live demos.
- On button click, calls `GET /recommend?title=<selected_title>` and renders the top 5 recommendations in bordered cards showing rank, title, genres, plot overview, and `match_score` via `st.metric` (formatted as `XX.X%`).
- Shows a clear `st.error` message if the API is unreachable or returns a non-200 status.

## 5. Non-Functional Requirements & Constraints
- **No large files in Git:** `model.joblib` (~200 MB) must stay in `.gitignore`. Generate it locally via `python train_model.py`.
- **Simplicity & Reliability:** Keep code clean, readable, and minimal. No external databases, Docker, or authentication required.
- **Demo Fallback:** FastAPI Swagger UI at `http://127.0.0.1:8000/docs` must always work independently as a backup if Streamlit has issues.
- **Model load time:** Expect several seconds on startup for `model.joblib`. Mention this in the README so the team does not assume the API has crashed.
- **Team Split:**
  - Member A: `clean_data.py`, `train_model.py`, `test_model.py`
  - Member B: `api.py`
  - Member C: `dashboard.py`, demo script & slides

## 6. Out of Scope (Do Not Add Unless Asked)
- Collaborative filtering / user accounts / watch history
- Neural network or LLM fine-tuning
- Cloud deployment or CI/CD pipelines
- External poster API fetching (unless time permits after full integration)

## 7. Testing (test_model.py)
- Pass condition 1: `recommend("The Dark Knight")` returns exactly 5 titles, none equal to the input movie.
- Pass condition 2: an unknown title (e.g., `"asdfgh"`) returns a not-found result and does not crash.
- Pass condition 3: `top_n=0` and `top_n=21` are rejected by the API with 422.
- The script prints `PASS` or `FAIL` for each condition and exits with a non-zero code if any fail.

## 8. Timeline (6 hours)
| Time | Task | Owner |
|---|---|---|
| 0:00–0:30 | Agree on scope, install dependencies, confirm dataset | All |
| 0:30–1:30 | Clean data (`clean_data.py`); build API and dashboard skeletons with dummy data | A; B, C |
| 1:30–2:30 | Train model (`train_model.py`); expose `/titles` and `/recommend` | A; B |
| 2:30–3:30 | Write `test_model.py`; connect dashboard to API | A; C (with B) |
| 3:30–4:30 | Integration testing: unknown titles, case differences, invalid `top_n` | All |
| 4:30–5:30 | Fix bugs; freeze features | All |
| 5:30–6:00 | Demo rehearsal, slides, README | All |

## 9. Run Commands (PowerShell)
```powershell
# 1. Install dependencies
pip install -r requirements.txt

# 2. Data & model pipeline
python clean_data.py
python train_model.py
python test_model.py

# 3. Start backend (Terminal 1)
uvicorn api:app --reload

# 4. Start frontend (Terminal 2)
streamlit run dashboard.py
```

## 10. Coding Assistant Guidelines
- Preserve the exact file names, API endpoint paths, and JSON response schemas defined above.
- Do not introduce heavy dependencies or unnecessary boilerplate.
- When modifying `dashboard.py`, keep graceful error handling for API connection failures.
- If adding optional enhancements (e.g., overlapping genre highlights or search filtering), keep changes isolated and non-breaking.