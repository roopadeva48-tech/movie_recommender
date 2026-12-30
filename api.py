"""Run with uvicorn api:app."""
from pathlib import Path
from typing import Annotated

import joblib
from fastapi import FastAPI, HTTPException, Query

app = FastAPI(title="Smart Movie Recommender API")
model = joblib.load(Path(__file__).with_name("model.joblib"))
movies = model["df"][["title", "genres", "overview"]].to_dict("records")
indices = {movie["title"].strip().casefold(): i for i, movie in enumerate(movies)}
titles = sorted(movie["title"] for movie in movies)


@app.get("/titles")
def get_titles() -> dict:
    return {"titles": titles}


@app.get("/recommend")
def recommend(title: str, top_n: Annotated[int, Query(ge=1, le=20)] = 5) -> dict:
    index = indices.get(title.strip().casefold())
    if index is None:
        raise HTTPException(status_code=404, detail="Movie not found")

    scores = model["sim"][index]
    ranked = (-scores).argsort(kind="stable")
    matches = ranked[ranked != index][:top_n]
    return {
        "movie": movies[index]["title"],
        "recommendations": [
            {**movies[i], "match_score": round(float(scores[i]) * 100, 1)}
            for i in matches
        ],
    }
