"""Streamlit frontend for the Smart Movie Recommender (Member C).

Run locally with:
    streamlit run dashboard.py
"""

import requests
import streamlit as st

API_BASE_URL = "http://127.0.0.1:8000"


@st.cache_data
def fetch_titles() -> list[str]:
    """Fetch and cache movie titles from GET /titles."""
    # TODO: Request f"{API_BASE_URL}/titles" and return response.json()["titles"]
    return []


def fetch_recommendations(title: str) -> dict:
    """Fetch top 5 recommendations from GET /recommend."""
    # TODO: Request f"{API_BASE_URL}/recommend" with params={"title": title}
    raise NotImplementedError("Implement fetch_recommendations()")


def main() -> None:
    """Render the Smart Movie Recommender dashboard."""
    st.set_page_config(page_title="Smart Movie Recommender", layout="centered")
    st.title("Smart Movie Recommender")

    # TODO:
    # 1. Fetch titles via fetch_titles() with graceful st.error handling
    # 2. Show searchable st.selectbox dropdown
    # 3. On button click, call fetch_recommendations() and render top 5 bordered
    #    cards with rank, title, genres, overview, and match_score via st.metric
    # 4. Show st.error if the API is unreachable or returns a non-200 status


if __name__ == "__main__":
    main()
