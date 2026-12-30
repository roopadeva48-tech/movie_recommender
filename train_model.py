"""Model training pipeline for the Smart Movie Recommender (Member A).

Loads `data/clean_movies.csv`, fits TF-IDF + Cosine Similarity with 2x weight
on genres, and saves `{"df": df, "sim": sim}` to `model.joblib`.
"""

from pathlib import Path

CLEAN_DATA_PATH = Path("data/clean_movies.csv")
MODEL_PATH = Path("model.joblib")


def train_and_save() -> None:
    """Fit TF-IDF vectorizer, compute cosine similarity matrix, and serialize."""
    # TODO:
    # 1. Load CLEAN_DATA_PATH with pandas
    # 2. Build combined text: (df["genres"] + " ") * 2 + df["overview"]
    # 3. Fit TfidfVectorizer(stop_words="english", max_features=5000, ngram_range=(1, 2))
    # 4. Compute pairwise cosine_similarity(matrix, matrix)
    # 5. Save {"df": df, "sim": sim} to MODEL_PATH via joblib.dump
    raise NotImplementedError("Implement train_and_save()")


if __name__ == "__main__":
    train_and_save()
