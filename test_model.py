"""CLI sanity check script for the trained movie recommender model (Member A)."""

from pathlib import Path

MODEL_PATH = Path("model.joblib")


def test_recommendations(title: str = "The Dark Knight", top_n: int = 5) -> None:
    """Load model.joblib and print top_n similar movies for a sample title."""
    # TODO:
    # 1. Load {"df": df, "sim": sim} from MODEL_PATH via joblib.load
    # 2. Perform case-insensitive, whitespace-trimmed lookup on df["title"]
    # 3. Print the top_n recommendations excluding the queried movie itself
    raise NotImplementedError("Implement test_recommendations()")


if __name__ == "__main__":
    test_recommendations()
