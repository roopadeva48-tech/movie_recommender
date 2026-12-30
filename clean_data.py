import ast
import json
from pathlib import Path
from typing import Callable, Optional

import pandas as pd

RAW_DATA_PATH = Path("data/movies.csv")
HOTSTAR_FALLBACK_PATH = Path("data/hotstar.csv")
CLEAN_DATA_PATH = Path("data/clean_movies.csv")
REQUIRED_COLUMNS = ["title", "genres", "overview"]
MAX_ROWS = 5000

TAMIL_RAW_PATHS = (Path("data/tamil_movies.csv"), Path("data/Tamil_movies_dataset.csv"))
TAMIL_CLEAN_PATH = Path("data/clean_tamil_movies.csv")
TAMIL_COLUMNS = ["title", "genres", "director", "actor"]

MOVIES_COLUMN_ALIASES = {
    "genre": "genres",
    "description": "overview",
}
TAMIL_COLUMN_ALIASES = {
    "MovieName": "title",
    "Genre": "genres",
    "Director": "director",
    "Actor": "actor",
}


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


def _normalize_text(series: pd.Series) -> pd.Series:
    """Fill nulls, collapse internal whitespace, and trim ends."""
    return (
        series.fillna("")
        .astype(str)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )


def _resolve_input_path(candidates: tuple[Path, ...]) -> Optional[Path]:
    """Return the first existing file path from candidates."""
    for path in candidates:
        if path.exists():
            return path
    return None


def _filter_hotstar_movies(df: pd.DataFrame) -> pd.DataFrame:
    """Keep only movie rows when a Hotstar-style `type` column is present."""
    if "type" not in df.columns:
        return df
    return df[df["type"].fillna("").astype(str).str.strip().str.casefold() == "movie"]


def _clean_frame(
    input_path: Path,
    output_path: Path,
    required_columns: list[str],
    column_aliases: dict[str, str],
    row_filter: Optional[Callable[[pd.DataFrame], pd.DataFrame]] = None,
    parse_genre_col: bool = False,
    max_rows: Optional[int] = None,
) -> pd.DataFrame:
    """Load, standardize, deduplicate, and export a dataset slice."""
    df = pd.read_csv(input_path)
    if row_filter is not None:
        df = row_filter(df)

    # Only rename aliases when the canonical target column is not already present.
    active_aliases = {
        src: dst
        for src, dst in column_aliases.items()
        if src in df.columns and dst not in df.columns
    }
    df = df.rename(columns=active_aliases)

    missing = [col for col in required_columns if col not in df.columns]
    if missing:
        raise ValueError(f"{input_path} is missing required columns: {missing}")

    df = df[required_columns].copy()
    for col in required_columns:
        df[col] = _normalize_text(df[col])

    if parse_genre_col and "genres" in df.columns:
        df["genres"] = _normalize_text(df["genres"].apply(parse_genres))

    feature_cols = [col for col in required_columns if col != "title"]
    has_title = df["title"] != ""
    has_features = df[feature_cols].ne("").any(axis=1) if feature_cols else True
    df = df[has_title & has_features]

    # Case-insensitive dedup keeps API lookup unambiguous (`GET /recommend?title=...`).
    title_key = df["title"].str.casefold()
    df = df.loc[~title_key.duplicated(keep="first")]

    if max_rows is not None:
        df = df.head(max_rows)
    df = df.reset_index(drop=True)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"Cleaned {input_path} -> {output_path}: {len(df)} rows")
    return df


def clean_dataset() -> None:
    """Clean primary movie dataset and optional Tamil dataset into data/."""
    primary_input = _resolve_input_path((RAW_DATA_PATH, HOTSTAR_FALLBACK_PATH))
    if primary_input is None:
        raise FileNotFoundError(
            f"Missing input dataset: expected {RAW_DATA_PATH} or {HOTSTAR_FALLBACK_PATH}"
        )

    _clean_frame(
        input_path=primary_input,
        output_path=CLEAN_DATA_PATH,
        required_columns=REQUIRED_COLUMNS,
        column_aliases=MOVIES_COLUMN_ALIASES,
        row_filter=_filter_hotstar_movies,
        parse_genre_col=True,
        max_rows=MAX_ROWS,
    )

    tamil_input = _resolve_input_path(TAMIL_RAW_PATHS)
    if tamil_input is not None:
        _clean_frame(
            input_path=tamil_input,
            output_path=TAMIL_CLEAN_PATH,
            required_columns=TAMIL_COLUMNS,
            column_aliases=TAMIL_COLUMN_ALIASES,
        )


if __name__ == "__main__":
    clean_dataset()
