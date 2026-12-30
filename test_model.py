"""Run API checks against the locally trained catalog."""
from fastapi.testclient import TestClient

from api import app

client = TestClient(app)


def test_recommendations():
    titles = client.get("/titles").json()["titles"]
    assert titles == sorted(set(titles))
    title = "The Dark Knight" if "The Dark Knight" in titles else "Avatar"
    result = client.get("/recommend", params={"title": f" {title.swapcase()} "}).json()
    assert result["movie"] == title
    rows = result["recommendations"]
    print(title, "→", ", ".join(row["title"] for row in rows))
    assert len(rows) == 5
    assert all(row["title"] != title and 0 <= row["match_score"] <= 100 for row in rows)
    scores = [row["match_score"] for row in rows]
    assert scores == sorted(scores, reverse=True)


def test_unknown_title():
    assert client.get("/recommend?title=asdfgh").status_code == 404


def test_limits():
    for limit in (0, 21):
        assert client.get("/recommend", params={"title": "Avatar", "top_n": limit}).status_code == 422


if __name__ == "__main__":
    failed = False
    for check in (test_recommendations, test_unknown_title, test_limits):
        try:
            check()
            print("PASS", check.__name__)
        except Exception as error:
            failed = True
            print("FAIL", check.__name__, repr(error))
    raise SystemExit(int(failed))
