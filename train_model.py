import re
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DATA_PATH = Path("data/clean_movies.csv")
TAMIL_META_PATH = Path("data/clean_tamil_movies.csv")
MODEL_PATH = Path("model.joblib")

TEXT_WEIGHT = 0.70
GENRE_WEIGHT = 0.30


def _clean_text(text: str) -> str:
    """Lowercase and remove punctuation for cleaner TF-IDF tokenization."""
    return re.sub(r"[^a-z0-9\s]", " ", str(text).lower())


def _normalize_person(value: str) -> str:
    """Collapse a person's name into one atomic token (e.g. 'Sundar C' -> 'sundarc')."""
    return re.sub(r"[^a-z0-9]", "", str(value).lower())


def _load_tamil_metadata(path: Path) -> dict[str, str]:
    """Build a lowercase-title -> normalized 'director actor' token map if available."""
    if not path.exists():
        return {}
    tm = pd.read_csv(path).fillna("")
    if "title" not in tm.columns:
        return {}

    meta_map: dict[str, str] = {}
    for _, row in tm.iterrows():
        key = str(row["title"]).strip().lower()
        if not key:
            continue
        tokens = [
            _normalize_person(row[col])
            for col in ("director", "actor")
            if col in tm.columns and str(row[col]).strip()
        ]
        tokens = [t for t in tokens if t]
        if tokens:
            meta_map[key] = " ".join(tokens)
    return meta_map


def train_model() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Could not find {DATA_PATH}. Run clean_data.py first.")

    # 1. Load cleaned dataset
    df = pd.read_csv(DATA_PATH).fillna("")
    required_cols = ["title", "genres", "overview"]
    missing = [col for col in required_cols if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns in {DATA_PATH}: {missing}")

    df = df[required_cols].reset_index(drop=True)

    # 2. Enrich overlapping titles with normalized Tamil director/actor tokens
    tamil_meta_map = _load_tamil_metadata(TAMIL_META_PATH)
    tamil_meta = df["title"].str.strip().str.lower().map(tamil_meta_map).fillna("")
    enriched_count = int((tamil_meta != "").sum())

    # 3. Build separate text (title + director/actor + overview) and genre features
    # Separating them stops 1-word genres (e.g., "Drama" at 34%) from drowning short plots.
    combined_text = (df["title"] + " " + tamil_meta + " " + df["overview"]).apply(_clean_text)

    text_tfidf = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=2,
        max_df=0.8,
    )
    text_matrix = text_tfidf.fit_transform(combined_text)
    text_sim = cosine_similarity(text_matrix, text_matrix)

    genre_tfidf = TfidfVectorizer(token_pattern=r"[a-zA-Z0-9-]+")
    genre_matrix = genre_tfidf.fit_transform(df["genres"].astype(str).str.lower())
    genre_sim = cosine_similarity(genre_matrix, genre_matrix)

    # 4. Blend plot/title/metadata similarity with exact genre similarity
    similarity_matrix = TEXT_WEIGHT * text_sim + GENRE_WEIGHT * genre_sim

    # 5. Save dataframe and similarity matrix (preserves api.py schema)
    artifact = {
        "df": df[["title", "genres", "overview"]],
        "sim": similarity_matrix,
    }
    joblib.dump(artifact, MODEL_PATH)

    size_mb = MODEL_PATH.stat().st_size / (1024 * 1024)
    print(f"Model saved to {MODEL_PATH} ({size_mb:.1f} MB)")
    print(f"Total movies indexed: {len(df)}")
    print(f"Tamil director/actor enriched rows: {enriched_count}")
    print(f"Text vocabulary size: {text_matrix.shape[1]}")
    print(f"Blend weights: {TEXT_WEIGHT:.2f} text + {GENRE_WEIGHT:.2f} genre")
    print(f"Similarity matrix shape: {similarity_matrix.shape}")


if __name__ == "__main__":
    train_model()
