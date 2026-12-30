"""Data cleaning pipeline for the Smart Movie Recommender (Member A).

Reads raw TMDB 5000 data from `data/movies.csv`, parses JSON genres, removes
missing/duplicate titles, caps at 5,000 rows, and writes `data/clean_movies.csv`.
"""

from pathlib import Path

RAW_DATA_PATH = Path("data/movies.csv")
CLEAN_DATA_PATH = Path("data/clean_movies.csv")
REQUIRED_COLUMNS = ["title", "genres", "overview"]
MAX_ROWS = 5000


def parse_genres(raw_genres: str) -> str:
    """Parse a JSON-formatted genres string into space-separated names.

    Falls back to raw text if parsing fails.
    """
    # TODO: Parse JSON list of dicts (e.g. '[{"id": 28, "name": "Action"}]')
    raise NotImplementedError("Implement parse_genres()")


def clean_dataset() -> None:
    """Load, clean, deduplicate, cap at MAX_ROWS, and save the dataset."""
    # TODO:
    # 1. Read RAW_DATA_PATH with pandas
    # 2. Retain REQUIRED_COLUMNS and fill NaN values with ""
    # 3. Apply parse_genres() to the "genres" column
    # 4. Drop empty titles and duplicate titles
    # 5. Cap at MAX_ROWS, reset index, and save to CLEAN_DATA_PATH
    raise NotImplementedError("Implement clean_dataset()")


if __name__ == "__main__":
    clean_dataset()
