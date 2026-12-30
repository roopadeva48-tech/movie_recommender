from pathlib import Path
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DATA_PATH = Path("data/clean_movies.csv")
MODEL_PATH = Path("model.joblib")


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

    # 2. Combine text features (genres weighted 2x so genre carries more weight)
    df["text"] = (df["genres"] + " ") * 2 + df["overview"]

    # 3. Convert text into numerical vectors using TF-IDF
    # max_features=5000 caps total unigrams + bigrams combined
    tfidf = TfidfVectorizer(
        stop_words="english",
        max_features=5000,
        ngram_range=(1, 2),
    )
    tfidf_matrix = tfidf.fit_transform(df["text"])

    # 4. Compute pairwise Cosine Similarity matrix
    similarity_matrix = cosine_similarity(tfidf_matrix, tfidf_matrix)

    # 5. Save dataframe (without temporary "text" column) and similarity matrix
    artifact = {
        "df": df[["title", "genres", "overview"]],
        "sim": similarity_matrix,
    }
    joblib.dump(artifact, MODEL_PATH)

    size_mb = MODEL_PATH.stat().st_size / (1024 * 1024)
    print(f"Model saved to {MODEL_PATH} ({size_mb:.1f} MB)")
    print(f"Total movies indexed: {len(df)}")
    print(f"Similarity matrix shape: {similarity_matrix.shape}")


if __name__ == "__main__":
    train_model()