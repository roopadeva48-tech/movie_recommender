"""FastAPI backend for the Smart Movie Recommender (Member B).

Run locally with:
    uvicorn api:app --reload

Endpoints:
    GET /titles                       -> {"titles": [...]}
    GET /recommend?title=...&top_n=5  -> {"movie": ..., "recommendations": [...]}
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException

MODEL_PATH = Path("model.joblib")

app = FastAPI(title="Smart Movie Recommender API")

# TODO: Load model.joblib ({"df": df, "sim": sim}) once at startup into memory.


@app.get("/titles")
def get_titles() -> dict:
    """Return a sorted list of all available movie titles."""
    # TODO: Return {"titles": sorted_titles}
    raise HTTPException(status_code=501, detail="Not implemented")


@app.get("/recommend")
def recommend(title: str, top_n: int = 5) -> dict:
    """Return the top_n most similar movies for the given title.

    Response schema (200 OK):
        {
            "movie": "<matched title>",
            "recommendations": [
                {
                    "title": "...",
                    "genres": "...",
                    "overview": "...",
                    "match_score": 48.2
                }
            ]
        }

    Raises:
        HTTPException(404): {"detail": "Movie not found"}
    """
    # TODO: Case-insensitive, whitespace-trimmed lookup; slice [1 : top_n + 1]
    raise HTTPException(status_code=501, detail="Not implemented")
