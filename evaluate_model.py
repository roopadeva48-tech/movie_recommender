import joblib
import numpy as np

data = joblib.load("model.joblib")
df, sim = data["df"], data["sim"]

K = 5
sample_size = min(500, len(df))  # Evaluate on 500 random movies for speed
rng = np.random.default_rng(42)
sample_indices = rng.choice(len(df), size=sample_size, replace=False)

genre_precisions = []
avg_similarities = []
recommended_set = set()

for idx in sample_indices:
    input_genres = set(str(df.iloc[idx]["genres"]).lower().split())
    
    # Get top K most similar movies (explicitly skip the movie itself even on 100% ties)
    scores = [
        item
        for item in sorted(enumerate(sim[idx]), key=lambda x: x[1], reverse=True)
        if item[0] != idx
    ][:K]
    
    matches = 0
    sim_scores = []
    for rec_idx, score in scores:
        recommended_set.add(rec_idx)
        rec_genres = set(str(df.iloc[rec_idx]["genres"]).lower().split())
        if input_genres & rec_genres:  # Checks for overlapping genre
            matches += 1
        sim_scores.append(score)
    
    genre_precisions.append(matches / K)
    avg_similarities.append(np.mean(sim_scores))

# Print summary metrics
precision_pct = np.mean(genre_precisions) * 100
similarity_pct = np.mean(avg_similarities) * 100
coverage_pct = (len(recommended_set) / len(df)) * 100

print("=== Model Evaluation Results (Top-5) ===")
print(f"Movies evaluated:       {sample_size}")
print(f"Genre Precision@{K}:      {precision_pct:.1f}%")
print(f"Avg Match Score:        {similarity_pct:.1f}%")
print(f"Catalog Coverage:       {coverage_pct:.1f}% ({len(recommended_set)}/{len(df)} movies)")