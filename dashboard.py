"""Streamlit frontend for the Smart Movie Recommender (Member C).

Run locally with:
    streamlit run dashboard.py
"""

import html
from typing import Any

import requests
import streamlit as st

API_BASE_URL = "http://127.0.0.1:8000"
REQUEST_TIMEOUT_SECONDS = 10

SAMPLE_DEMO_MOVIES: dict[str, list[dict[str, Any]]] = {
    "The Dark Knight": [
        {
            "title": "The Dark Knight Rises",
            "genres": "Action Crime Drama Thriller",
            "overview": (
                "Following the death of District Attorney Harvey Dent, Batman assumes "
                "responsibility for Dent's crimes to protect the late attorney's reputation "
                "and is subsequently hunted by the Gotham City Police Department."
            ),
            "match_score": 48.2,
        },
        {
            "title": "Batman Begins",
            "genres": "Action Crime Drama",
            "overview": (
                "Driven by tragedy, billionaire Bruce Wayne dedicates his life to "
                "uncovering and defeating the corruption that plagues his home, Gotham City."
            ),
            "match_score": 41.7,
        },
        {
            "title": "Batman Returns",
            "genres": "Action Fantasy",
            "overview": (
                "Having defeated the Joker, Batman now faces the Penguin—a warped and "
                "deformed individual who is intent on being accepted into Gotham society."
            ),
            "match_score": 33.4,
        },
        {
            "title": "Inception",
            "genres": "Action Thriller Science Fiction Mystery Adventure",
            "overview": (
                "Cobb, a skilled thief who commits corporate espionage by infiltrating "
                "the subconscious of his targets is offered a chance to regain his old life."
            ),
            "match_score": 28.9,
        },
        {
            "title": "Sin City",
            "genres": "Action Thriller Crime",
            "overview": (
                "Welcome to Sin City. This town beckons to the tough, the corrupt, "
                "the brokenhearted. Some call it dark... Hard-boiled."
            ),
            "match_score": 26.1,
        },
    ]
}

CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 960px;
    }
    .hero-subtitle {
        color: #9ca3af;
        font-size: 1.02rem;
        margin-top: -0.5rem;
        margin-bottom: 1.5rem;
    }
    .genre-pill {
        display: inline-block;
        padding: 0.2rem 0.6rem;
        margin: 0.15rem 0.3rem 0.15rem 0;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 500;
        background-color: rgba(99, 102, 241, 0.14);
        color: #818cf8;
        border: 1px solid rgba(99, 102, 241, 0.3);
    }
    .rank-badge {
        display: inline-block;
        padding: 0.15rem 0.55rem;
        border-radius: 6px;
        font-size: 0.78rem;
        font-weight: 700;
        background-color: rgba(16, 185, 129, 0.15);
        color: #34d399;
        margin-bottom: 0.35rem;
    }
    .overview-text {
        color: #d1d5db;
        font-size: 0.94rem;
        line-height: 1.55;
        margin-top: 0.5rem;
    }
</style>
"""


def _extract_error_detail(response: requests.Response) -> str:
    """Extract a readable error detail from a non-200 API response."""
    try:
        payload = response.json()
        if isinstance(payload, dict) and "detail" in payload:
            return str(payload["detail"])
    except ValueError:
        pass
    return response.text.strip() or f"HTTP {response.status_code}"


@st.cache_data(ttl=300, show_spinner=False)
def fetch_titles() -> list[str]:
    """Fetch and cache movie titles from GET /titles."""
    response = requests.get(
        f"{API_BASE_URL}/titles",
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    if response.status_code != 200:
        raise RuntimeError(
            f"Failed to load titles ({response.status_code}): {_extract_error_detail(response)}"
        )

    payload = response.json()
    titles = payload.get("titles", [])
    if not isinstance(titles, list):
        raise RuntimeError("Invalid response format from GET /titles.")
    return titles


def fetch_recommendations(title: str, top_n: int = 5) -> dict[str, Any]:
    """Fetch top_n recommendations from GET /recommend."""
    response = requests.get(
        f"{API_BASE_URL}/recommend",
        params={"title": title, "top_n": top_n},
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    if response.status_code != 200:
        raise RuntimeError(
            f"API returned {response.status_code}: {_extract_error_detail(response)}"
        )

    payload = response.json()
    if not isinstance(payload, dict) or "recommendations" not in payload:
        raise RuntimeError("Invalid response format from GET /recommend.")
    return payload


def _format_genre_pills(genres: str) -> str:
    """Render space-separated genres as styled HTML pills."""
    tokens = [token.strip() for token in genres.split() if token.strip()]
    if not tokens:
        return '<span class="genre-pill">Uncategorized</span>'
    return "".join(f'<span class="genre-pill">{html.escape(token)}</span>' for token in tokens)


def _render_recommendation_card(rank: int, movie: dict[str, Any]) -> None:
    """Render a single bordered recommendation card."""
    title = str(movie.get("title", "Untitled"))
    genres = str(movie.get("genres", "")).strip()
    overview = str(movie.get("overview", "")).strip() or "No plot overview available."
    raw_score = float(movie.get("match_score", 0.0))
    clamped_progress = min(max(raw_score / 100.0, 0.0), 1.0)

    with st.container(border=True):
        info_col, score_col = st.columns([4, 1.3], vertical_alignment="top")

        with info_col:
            st.markdown(f'<span class="rank-badge">#{rank} Match</span>', unsafe_allow_html=True)
            st.subheader(title)
            st.markdown(_format_genre_pills(genres), unsafe_allow_html=True)
            st.markdown(f'<p class="overview-text">{html.escape(overview)}</p>', unsafe_allow_html=True)

        with score_col:
            st.metric(label="Match Score", value=f"{raw_score:.1f}%")
            st.progress(clamped_progress)


def _render_sidebar(api_online: bool, title_count: int) -> tuple[int, bool]:
    """Render sidebar controls and return (top_n, demo_mode)."""
    with st.sidebar:
        st.header("Controls")

        if api_online:
            st.success(f"API Connected ({title_count:,} movies)")
        else:
            st.warning("API Offline (`127.0.0.1:8000`)")

        top_n = st.slider(
            "Number of recommendations",
            min_value=1,
            max_value=20,
            value=5,
            step=1,
            help="Matches the API's supported top_n range (1–20).",
        )

        demo_mode = st.toggle(
            "Preview with sample data",
            value=False,
            help="Preview the dashboard layout offline while the FastAPI backend is not running.",
        )

        if st.button("Refresh Movie List", use_container_width=True):
            fetch_titles.clear()
            st.rerun()

        st.divider()
        st.caption(
            "Powered by **TF-IDF + Cosine Similarity** (2x genre weighting) "
            "via FastAPI & Streamlit."
        )

    return top_n, demo_mode


def main() -> None:
    """Render the Smart Movie Recommender dashboard."""
    st.set_page_config(
        page_title="Smart Movie Recommender",
        page_icon="🎬",
        layout="centered",
    )
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    st.title("🎬 Smart Movie Recommender")
    st.markdown(
        '<p class="hero-subtitle">'
        "Discover similar movies based on genres and plot descriptions."
        "</p>",
        unsafe_allow_html=True,
    )

    titles: list[str] = []
    api_error: str | None = None

    try:
        titles = fetch_titles()
    except requests.RequestException as exc:
        api_error = (
            f"Could not reach the recommender API at `{API_BASE_URL}`. "
            f"Start the backend with `uvicorn api:app --reload`.\n\nDetails: {exc}"
        )
    except RuntimeError as exc:
        api_error = str(exc)

    top_n, demo_mode = _render_sidebar(api_online=api_error is None, title_count=len(titles))

    if demo_mode:
        st.info("Showing offline sample preview data. Turn off **Preview with sample data** to query the live API.")
        available_titles = list(SAMPLE_DEMO_MOVIES.keys())
    else:
        if api_error:
            st.error(api_error)
            return
        if not titles:
            st.warning("No movies were returned by the API.")
            return
        available_titles = titles

    with st.container(border=True):
        search_col, btn_col = st.columns([3.5, 1.3], vertical_alignment="bottom")
        with search_col:
            selected_title = st.selectbox(
                "Choose a movie you enjoyed",
                options=available_titles,
                index=0,
                placeholder="Type to search movie titles...",
            )
        with btn_col:
            recommend_clicked = st.button(
                "Recommend",
                type="primary",
                use_container_width=True,
            )

    if recommend_clicked and selected_title:
        if demo_mode:
            result = {
                "movie": selected_title,
                "recommendations": SAMPLE_DEMO_MOVIES[selected_title][:top_n],
            }
        else:
            try:
                with st.spinner(f"Finding top {top_n} matches for '{selected_title}'..."):
                    result = fetch_recommendations(selected_title, top_n=top_n)
            except requests.RequestException as exc:
                st.error(f"Connection error while fetching recommendations: {exc}")
                return
            except RuntimeError as exc:
                st.error(str(exc))
                return

        matched_movie = result.get("movie", selected_title)
        recommendations = result.get("recommendations", [])

        if not recommendations:
            st.info(f"No recommendations returned for **{matched_movie}**.")
            return

        st.markdown(f"### Top {len(recommendations)} movies similar to **{matched_movie}**")
        for rank, movie in enumerate(recommendations, start=1):
            _render_recommendation_card(rank, movie)


if __name__ == "__main__":
    main()
