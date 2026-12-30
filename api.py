import joblib
from fastapi import FastAPI, HTTPException, Query

app = FastAPI(title="Movie Recommender API")
data = joblib.load("model.joblib")
df, sim = data["df"], data["sim"]

@app.get("/titles")
def get_titles():
    return {"titles": sorted(df["title"].tolist())}

@app.get("/recommend")
def recommend(
    title: str,
    top_n: int = Query(5, ge=1, le=20, description="Number of recommendations (1 to 20)"),
):
    matches = df.index[df["title"].str.strip().str.lower() == title.strip().lower()]
    if len(matches) == 0:
        raise HTTPException(status_code=404, detail="Movie not found")
    idx = matches[0]
    scores = [
        item
        for item in sorted(enumerate(sim[idx]), key=lambda x: x[1], reverse=True)
        if item[0] != idx
    ][:top_n]
    recs = [
        {
            "title": df.iloc[i]["title"],
            "genres": df.iloc[i]["genres"],
            "overview": df.iloc[i]["overview"],
            "match_score": round(float(score) * 100, 1),
        }
        for i, score in scores
    ]
    return {"movie": df.iloc[idx]["title"], "recommendations": recs}