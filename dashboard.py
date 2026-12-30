"""Streamlit frontend for the Smart Movie Recommender (Member C).

Run locally with:
    streamlit run dashboard.py
"""

import html
import time
from typing import Any

import requests
import streamlit as st

API_BASE_URL = "http://127.0.0.1:8000"
REQUEST_TIMEOUT_SECONDS = 10
AUTO_SLIDE_SECONDS = 3


def _build_wireframe_movies(count: int = 5) -> list[dict[str, Any]]:
    """Build neutral wireframe placeholder items (Movie 1..Movie N)."""
    return [
        {
            "title": f"Movie {i}",
            "genres": "Genre 1  Genre 2",
            "overview": f"Wireframe plot overview placeholder for Movie {i}.",
            "match_score": None,
            "tag": "WIREFRAME",
        }
        for i in range(1, count + 1)
    ]


CINEMATIC_CSS = """
<style>
    .stApp {
        background: radial-gradient(circle at 65% 20%, #15171e 0%, #0b0c10 60%, #070709 100%);
        color: #f8fafc;
    }
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }
    [data-testid="stSidebar"] {
        background-color: #0d0e13;
        border-right: 1px solid rgba(255, 255, 255, 0.08);
    }

    @keyframes fadeInUp {
        from { opacity: 0; transform: translateY(14px); }
        to { opacity: 1; transform: translateY(0); }
    }
    @keyframes shimmerSweep {
        0% { background-position: -600px 0; }
        100% { background-position: 600px 0; }
    }
    @keyframes slideTimer {
        from { width: 0%; }
        to { width: 100%; }
    }

    .skeleton-hero {
        border-radius: 18px;
        padding: 2rem;
        background: linear-gradient(90deg, #121318 25%, #1d1f27 50%, #121318 75%);
        background-size: 1200px 100%;
        animation: shimmerSweep 1.2s infinite linear;
        border: 1px dashed rgba(255, 255, 255, 0.16);
        min-height: 260px;
        margin-bottom: 1.2rem;
    }
    .skeleton-card {
        border-radius: 12px;
        height: 190px;
        background: linear-gradient(90deg, #121318 25%, #1d1f27 50%, #121318 75%);
        background-size: 1200px 100%;
        animation: shimmerSweep 1.2s infinite linear;
        border: 1px dashed rgba(255, 255, 255, 0.14);
    }
    .loader-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.4rem 0.95rem;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.06);
        border: 1px solid rgba(255, 255, 255, 0.18);
        color: #e2e8f0;
        font-size: 0.84rem;
        font-weight: 600;
        margin-bottom: 1rem;
    }

    .top-nav {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.4rem 0 1.1rem 0;
        border-bottom: 1px solid rgba(255, 255, 255, 0.08);
        margin-bottom: 1.3rem;
    }
    .brand-logo {
        font-size: 1.4rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        color: #ffffff;
    }
    .brand-logo span { color: #f5c518; }
    .status-pill {
        padding: 0.25rem 0.75rem;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 600;
        border: 1px solid rgba(255, 255, 255, 0.18);
        background: rgba(255, 255, 255, 0.05);
        color: #cbd5e1;
    }

    .hero-stage {
        position: relative;
        border-radius: 18px;
        padding: 1.8rem 2rem 2.1rem 2rem;
        background: linear-gradient(135deg, rgba(255,255,255,0.04) 0%, rgba(255,255,255,0.01) 100%);
        border: 1px dashed rgba(255, 255, 255, 0.2);
        overflow: hidden;
        animation: fadeInUp 0.45s ease-out both;
        margin-bottom: 0.9rem;
    }
    .hero-stage-live {
        border-style: solid;
        border-color: rgba(255, 255, 255, 0.14);
    }
    .timeline-marker {
        display: flex;
        align-items: center;
        gap: 0.55rem;
        font-size: 0.85rem;
        font-weight: 600;
        color: #cbd5e1;
        margin-bottom: 0.65rem;
    }
    .timeline-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: #f5c518;
    }
    .hero-title-row {
        display: flex;
        align-items: flex-start;
        gap: 1rem;
        margin-bottom: 0.55rem;
    }
    .hero-index {
        font-size: 3.2rem;
        font-weight: 200;
        line-height: 0.95;
        color: rgba(255, 255, 255, 0.85);
    }
    .hero-movie-title {
        font-size: 2rem;
        font-weight: 700;
        line-height: 1.15;
        color: #ffffff;
        margin: 0;
    }
    .spec-badge {
        display: inline-block;
        padding: 0.14rem 0.5rem;
        margin-right: 0.35rem;
        border-radius: 4px;
        font-size: 0.7rem;
        font-weight: 600;
        border: 1px solid rgba(255, 255, 255, 0.24);
        color: #cbd5e1;
        background: rgba(255, 255, 255, 0.04);
    }
    .hero-overview {
        color: #94a3b8;
        font-size: 0.94rem;
        line-height: 1.55;
        margin-top: 0.8rem;
        max-width: 600px;
    }
    .timer-track {
        position: absolute;
        left: 0;
        bottom: 0;
        width: 100%;
        height: 3px;
        background: rgba(255, 255, 255, 0.06);
    }
    .timer-fill {
        height: 100%;
        background: #f5c518;
        animation: slideTimer 3s linear forwards;
    }

    .poster-wrap {
        animation: fadeInUp 0.45s ease-out both;
    }
    .poster-num {
        font-size: 0.78rem;
        font-weight: 600;
        color: #94a3b8;
        margin-bottom: 0.35rem;
    }
    .poster-card {
        border-radius: 12px;
        padding: 1rem 0.85rem;
        height: 195px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        background: rgba(255, 255, 255, 0.025);
        border: 1px dashed rgba(255, 255, 255, 0.2);
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    .poster-card:hover {
        transform: translateY(-4px);
        border-color: #f5c518;
    }
    .poster-tag {
        align-self: flex-end;
        font-size: 0.65rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        padding: 0.16rem 0.42rem;
        border-radius: 4px;
        border: 1px solid rgba(255, 255, 255, 0.2);
        color: #cbd5e1;
    }
    .poster-title {
        font-size: 1rem;
        font-weight: 700;
        color: #ffffff;
    }
    .poster-genres {
        font-size: 0.74rem;
        color: #94a3b8;
        margin-top: 0.25rem;
    }
    .genre-pill {
        display: inline-block;
        padding: 0.18rem 0.55rem;
        margin: 0.15rem 0.28rem 0.15rem 0;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 500;
        background-color: rgba(255, 255, 255, 0.06);
        color: #cbd5e1;
        border: 1px solid rgba(255, 255, 255, 0.18);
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
        return '<span class="genre-pill">Genre</span>'
    return "".join(f'<span class="genre-pill">{html.escape(token)}</span>' for token in tokens)


def _render_loading_animation() -> None:
    """Display an animated wireframe shimmer skeleton on initial load."""
    placeholder = st.empty()
    with placeholder.container():
        st.markdown(
            '<div class="loader-pill">Loading Top 5 Showcase...</div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="skeleton-hero"></div>', unsafe_allow_html=True)
        cols = st.columns(4)
        for col in cols:
            with col:
                st.markdown('<div class="skeleton-card"></div>', unsafe_allow_html=True)
    time.sleep(0.6)
    placeholder.empty()


def _render_hero(movie: dict[str, Any], index: int, is_live: bool, auto_play: bool) -> None:
    """Render the featured movie hero banner with a 3-second progress bar."""
    title = html.escape(str(movie.get("title", "Movie")))
    genres = html.escape(str(movie.get("genres", "Genre 1  Genre 2")).strip())
    overview = html.escape(str(movie.get("overview", "")).strip())
    tag = html.escape(str(movie.get("tag", "WIREFRAME")))
    score = movie.get("match_score")
    score_badge = (
        f'<span class="spec-badge">{float(score):.1f}% Match</span>'
        if score is not None
        else '<span class="spec-badge">Score: --.-%</span>'
    )
    stage_class = "hero-stage hero-stage-live" if is_live else "hero-stage"
    timer_bar = '<div class="timer-track"><div class="timer-fill"></div></div>' if auto_play else ""

    st.markdown(
        f"""
        <div class="{stage_class}">
            <div class="timeline-marker">
                <span class="timeline-dot"></span>
                <span>Top 5 Showcase • Auto-advances every {AUTO_SLIDE_SECONDS}s</span>
            </div>
            <div class="hero-title-row">
                <div class="hero-index">{index + 1:02d}</div>
                <div>
                    <h1 class="hero-movie-title">{title}</h1>
                    <div style="margin-top: 0.45rem;">
                        <span class="spec-badge">{tag}</span>
                        {score_badge}
                        <span style="color:#94a3b8; font-size:0.82rem;">{genres}</span>
                    </div>
                </div>
            </div>
            <p class="hero-overview">{overview}</p>
            {timer_bar}
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_top5_strip(movies: list[dict[str, Any]], active_idx: int) -> None:
    """Render the remaining 4 showcase cards (excluding the active hero movie)."""
    other_movies = [(idx, movie) for idx, movie in enumerate(movies) if idx != active_idx]
    cols = st.columns(len(other_movies), gap="medium")
    for pos, (col, (idx, movie)) in enumerate(zip(cols, other_movies)):
        title = html.escape(str(movie.get("title", f"Movie {idx + 1}")))
        genres = html.escape(str(movie.get("genres", "Genre 1 · Genre 2")))
        tag = html.escape(str(movie.get("tag", "WIREFRAME")))
        delay = f"{0.06 * pos:.2f}s"

        with col:
            st.markdown(
                f"""
                <div class="poster-wrap" style="animation-delay: {delay};">
                    <div class="poster-num">{idx + 1:02d}</div>
                    <div class="poster-card">
                        <span class="poster-tag">{tag}</span>
                        <div>
                            <div class="poster-title">{title}</div>
                            <div class="poster-genres">{genres}</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button(f"Select {idx + 1:02d}", key=f"select_top_{idx}", use_container_width=True):
                st.session_state.hero_idx = idx
                st.session_state.skip_next_auto = True
                st.rerun()


def _render_recommendation_card(rank: int, movie: dict[str, Any]) -> None:
    """Render a bordered recommendation card with match score metric."""
    title = str(movie.get("title", f"Recommendation {rank}"))
    genres = str(movie.get("genres", "")).strip()
    overview = str(movie.get("overview", "")).strip() or "No plot overview available."
    raw_score = float(movie.get("match_score", 0.0))
    clamped_progress = min(max(raw_score / 100.0, 0.0), 1.0)

    with st.container(border=True):
        info_col, score_col = st.columns([4, 1.3], vertical_alignment="top")
        with info_col:
            st.markdown(f"**#{rank:02d} — {title}**")
            st.markdown(_format_genre_pills(genres), unsafe_allow_html=True)
            st.caption(overview)
        with score_col:
            st.metric(label="Match Score", value=f"{raw_score:.1f}%")
            st.progress(clamped_progress)


def _render_sidebar(api_online: bool, title_count: int) -> tuple[int, bool]:
    """Render sidebar controls and return (top_n, auto_play)."""
    with st.sidebar:
        st.header("Controls")
        if api_online:
            st.success(f"API Connected ({title_count:,} movies)")
        else:
            st.info("Wireframe Mode (API Offline)")

        auto_play = st.toggle(
            f"Auto-advance every {AUTO_SLIDE_SECONDS}s",
            value=True,
        )
        top_n = st.slider(
            "Recommendations count",
            min_value=1,
            max_value=20,
            value=5,
            step=1,
        )

        if st.button("Replay Loading Animation", use_container_width=True):
            st.session_state.has_loaded = False
            st.rerun()

        if st.button("Refresh Movie List", use_container_width=True):
            fetch_titles.clear()
            st.rerun()

        st.divider()
        st.caption("TF-IDF + Cosine Similarity (2x genre weight) • FastAPI & Streamlit")

    return top_n, auto_play


def _render_showcase_carousel(
    showcase_movies: list[dict[str, Any]],
    is_live: bool,
    auto_play: bool,
) -> str:
    """Render the auto-advancing Top 5 showcase and return the featured title."""
    count = len(showcase_movies)
    if st.session_state.get("skip_next_auto"):
        st.session_state.skip_next_auto = False
    elif auto_play and st.session_state.get("carousel_primed"):
        st.session_state.hero_idx = (st.session_state.hero_idx + 1) % count
    else:
        st.session_state.carousel_primed = True

    active_idx = st.session_state.hero_idx % count
    featured_movie = showcase_movies[active_idx]

    _render_hero(featured_movie, active_idx, is_live=is_live, auto_play=auto_play)

    prev_col, next_col, _ = st.columns([0.8, 0.8, 7.4])
    with prev_col:
        if st.button("◀", key="hero_prev", use_container_width=True, help="Previous movie"):
            st.session_state.hero_idx = (active_idx - 1) % count
            st.session_state.skip_next_auto = True
            st.rerun()
    with next_col:
        if st.button("▶", key="hero_next", use_container_width=True, help="Next movie"):
            st.session_state.hero_idx = (active_idx + 1) % count
            st.session_state.skip_next_auto = True
            st.rerun()

    st.markdown("#### Top 5 Movies")
    _render_top5_strip(showcase_movies, active_idx)
    return str(featured_movie["title"])


def main() -> None:
    """Render the Smart Movie Recommender dashboard."""
    st.set_page_config(
        page_title="Smart Movie Recommender",
        page_icon="🎬",
        layout="wide",
    )
    st.markdown(CINEMATIC_CSS, unsafe_allow_html=True)

    if "hero_idx" not in st.session_state:
        st.session_state.hero_idx = 0
    if "has_loaded" not in st.session_state:
        st.session_state.has_loaded = False

    if not st.session_state.has_loaded:
        _render_loading_animation()
        st.session_state.has_loaded = True

    titles: list[str] = []
    api_error: str | None = None
    try:
        titles = fetch_titles()
    except requests.RequestException as exc:
        api_error = f"API offline at `{API_BASE_URL}` ({exc}). Showing wireframe placeholders."
    except RuntimeError as exc:
        api_error = str(exc)

    api_online = api_error is None
    top_n, auto_play = _render_sidebar(api_online=api_online, title_count=len(titles))

    status_label = (
        f"Live API • {len(titles):,} Titles" if api_online else "Wireframe Mode"
    )
    st.markdown(
        f"""
        <div class="top-nav">
            <div class="brand-logo">Cine<span>Match</span></div>
            <div class="status-pill">{status_label}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if api_online and titles:
        unique_titles = list(dict.fromkeys(t.strip() for t in titles if t and t.strip()))
        showcase_movies = [
            {
                "title": t,
                "genres": "Loaded from API",
                "overview": "Select Recommend below to compute similar movies from the trained model.",
                "match_score": None,
                "tag": "LIVE",
            }
            for t in unique_titles[:5]
        ]
        available_titles = unique_titles
    else:
        showcase_movies = _build_wireframe_movies(5)
        available_titles = [m["title"] for m in showcase_movies]

    # Auto-advancing 3-second fragment for the Top 5 showcase
    if auto_play:
        @st.fragment(run_every=AUTO_SLIDE_SECONDS)
        def _auto_carousel_fragment() -> None:
            _render_showcase_carousel(showcase_movies, is_live=api_online, auto_play=True)

        _auto_carousel_fragment()
    else:
        _render_showcase_carousel(showcase_movies, is_live=api_online, auto_play=False)

    st.divider()

    # Searchable recommender input
    search_col, btn_col = st.columns([4, 1.3], vertical_alignment="bottom")
    with search_col:
        selected_title = st.selectbox(
            "Select a movie",
            options=available_titles,
            index=0,
        )
    with btn_col:
        recommend_clicked = st.button(
            "Recommend",
            type="primary",
            use_container_width=True,
        )

    if recommend_clicked and selected_title:
        if api_error:
            st.error(api_error)
            return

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
        raw_recommendations = result.get("recommendations", [])

        seen_titles: set[str] = {str(matched_movie).strip().lower()}
        recommendations: list[dict[str, Any]] = []
        for rec in raw_recommendations:
            rec_title = str(rec.get("title", "")).strip()
            key = rec_title.lower()
            if rec_title and key not in seen_titles:
                seen_titles.add(key)
                recommendations.append(rec)

        if not recommendations:
            st.info(f"No recommendations found for **{matched_movie}**.")
            return

        st.markdown(f"### Top {len(recommendations)} Matches for **{matched_movie}**")
        for rank, movie in enumerate(recommendations, start=1):
            _render_recommendation_card(rank, movie)


if __name__ == "__main__":
    main()
