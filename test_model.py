import sys
import joblib
from fastapi.testclient import TestClient
from api import app

all_passed = True

def check(name: str, condition: bool, detail: str = ""):
    global all_passed
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {name}" + (f" — {detail}" if detail else ""))
    if not condition:
        all_passed = False

# Load model and verify basic artifact integrity
data = joblib.load("model.joblib")
df, sim = data["df"], data["sim"]
client = TestClient(app)

# Pass condition 1: Valid movie returns 5 distinct recommendations (none equal to input)
test_title = "Butterfly"
res1 = client.get("/recommend", params={"title": test_title})
recs = res1.json().get("recommendations", []) if res1.status_code == 200 else []
titles = [r["title"] for r in recs]
check(
    f"'{test_title}' returns 5 distinct recommendations",
    res1.status_code == 200 and len(titles) == 5 and test_title not in titles,
    f"got {len(titles)} items: {titles}",
)

# Case-insensitive check using another title from your dataset
res_case = client.get("/recommend", params={"title": "traffic"})
check(
    "Case-insensitive lookup ('traffic') works",
    res_case.status_code == 200 and res_case.json().get("movie") == "Traffic",
    f"status={res_case.status_code}",
)

# Pass condition 2: Unknown title returns 404 without crashing
res2 = client.get("/recommend", params={"title": "asdfgh"})
check(
    "Unknown movie returns 404",
    res2.status_code == 404 and res2.json().get("detail") == "Movie not found",
    f"status={res2.status_code}",
)

# Pass condition 3: top_n=0 and top_n=21 return 422
res3a = client.get("/recommend", params={"title": test_title, "top_n": 0})
res3b = client.get("/recommend", params={"title": test_title, "top_n": 21})
check(
    "top_n out of range (0 and 21) returns 422",
    res3a.status_code == 422 and res3b.status_code == 422,
    f"top_n=0 -> {res3a.status_code}, top_n=21 -> {res3b.status_code}",
)

if not all_passed:
    sys.exit(1)

print("\nAll tests passed!")