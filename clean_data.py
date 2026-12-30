import ast
import json
from pathlib import Path
import pandas as pd

RAW_DATA_PATH = Path("data/movies.csv")
CLEAN_DATA_PATH = Path("data/clean_movies.csv")
REQUIRED_COLUMNS = ["title", "genres", "overview"]
MAX_ROWS = 5000


def parse_genres(raw_genres: str) -> str:
    """Parse JSON or Python-literal genre list into space-separated names."""
    if not isinstance(raw_genres, str) or not raw_genres.strip():
        return ""

    for parser in (json.loads, ast.literal_eval):
        try:
            items = parser(raw_genres)
            if isinstance(items, list):
                names = [g["name"] for g in items if isinstance(g, dict) and "name" in g]
                return " ".join(names)
        except (ValueError, SyntaxError, TypeError, KeyError):
            continue

    return raw_genres


def clean_dataset() -> None:
    df = pd.read_csv(RAW_DATA_PATH)
    df = df[REQUIRED_COLUMNS].fillna("")

    df["title"] = df["title"].astype(str).str.strip()
    df["genres"] = df["genres"].astype(str).apply(parse_genres)
    df["overview"] = df["overview"].astype(str)

    df = df[df["title"] != ""]
    df = df.drop_duplicates(subset="title")
    df = df.head(MAX_ROWS).reset_index(drop=True)

    CLEAN_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN_DATA_PATH, index=False)
    print("Rows after cleaning:", len(df))


if __name__ == "__main__":
    clean_dataset()