"""Run with streamlit run dashboard.py."""
import os
from html import escape

import requests
import streamlit as st
import streamlit.components.v1 as components

from posters import poster_urls

API_BASE_URL = "http://127.0.0.1:8000"


@st.cache_data
def fetch_titles() -> list[str]:
    response = requests.get(f"{API_BASE_URL}/titles", timeout=5)
    response.raise_for_status()
    return response.json()["titles"]


def fetch_recommendations(title: str) -> dict:
    response = requests.get(f"{API_BASE_URL}/recommend", params={"title": title}, timeout=5)
    response.raise_for_status()
    return response.json()


def show_poster(row, url):
    initials = "".join(word[0] for word in row["title"].split()[:2]).upper()
    hue = sum(map(ord, row["genres"].casefold())) % 360
    image = ""
    if isinstance(url, str) and url.startswith(("https://image.tmdb.org/", "https://upload.wikimedia.org/")):
        image = f"""<img src="{escape(url)}" alt="{escape(row['title'])} poster"
            style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"
            onerror="this.remove()">"""
    components.html(f"""
        <body style="margin:0">
        <div style="position:relative;overflow:hidden;border-radius:10px;max-width:120px;
            aspect-ratio:2/3;display:grid;place-items:center;color:white;font:bold 32px sans-serif;
            background:linear-gradient(145deg,hsl({hue},52%,40%),#131728)">
            {escape(initials)}{image}
        </div></body>""", height=180)


def main() -> None:
    st.set_page_config(page_title="Smart Movie Recommender", layout="centered")
    st.title("Smart Movie Recommender")
    try:
        title = st.selectbox("Choose a movie", fetch_titles())
        if not st.button("Recommend", type="primary"):
            return
        rows = fetch_recommendations(title)["recommendations"]
    except requests.RequestException as error:
        st.error(f"Could not load movies. Check the API at {API_BASE_URL}. {error}")
        return

    with st.spinner("Loading posters…"):
        urls = poster_urls([row["title"] for row in rows])
    for rank, row in enumerate(rows, 1):
        with st.container(border=True):
            art, details, score = st.columns([1.2, 3, 1])
            with art:
                show_poster(row, urls[row["title"]])
            details.subheader(f"{rank}. {row['title']}")
            details.caption(row["genres"])
            details.write(row["overview"])
            score.metric("Match", f"{row['match_score']:.1f}%")


    if os.getenv("TMDB_API_KEY", "").strip():
        st.caption("This product uses the TMDB API but is not endorsed or certified by TMDB.")
    else:
        st.caption("Thumbnails from Wikipedia")


if __name__ == "__main__":
    main()
