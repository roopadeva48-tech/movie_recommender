"""Build the local similarity model from the cleaned catalog."""
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "model.joblib"


def train_and_save() -> None:
    df = pd.read_csv(ROOT / "data/clean_movies.csv", keep_default_na=False)
    text = (df["genres"] + " ") * 2 + df["overview"]
    vectorizer = TfidfVectorizer(stop_words="english", max_features=5000, ngram_range=(1, 2))
    matrix = vectorizer.fit_transform(text)
    joblib.dump({"df": df, "sim": cosine_similarity(matrix)}, MODEL_PATH)
    print(f"Saved {len(df)} movies to {MODEL_PATH}")


if __name__ == "__main__":
    train_and_save()
