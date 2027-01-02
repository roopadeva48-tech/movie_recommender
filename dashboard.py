"""Streamlit frontend for the Smart Movie Recommender (Member C).

Run locally with:
    streamlit run dashboard.py
"""

import base64
import html
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import pandas as pd
import requests
import streamlit as st

from poster_fetcher import attach_posters

API_BASE_URL = "http://127.0.0.1:8000"
CLEAN_DATA_PATH = Path("data/clean_movies.csv")
REQUEST_TIMEOUT_SECONDS = 10
AUTO_SLIDE_SECONDS = 3
GRID_COLUMNS = 4
STICKER_DIR = Path("assets/stickers")

STICKER_SETS: list[list[dict[str, str]]] = [
    [
        {"file": "sticker_1.png", "side": "left", "top": "70px", "edge": "18px", "width": "115px", "rot": "-8deg"},
        {"file": "sticker_3.png", "side": "left", "top": "295px", "edge": "14px", "width": "120px", "rot": "7deg"},
        {"file": "sticker_4.png", "side": "left", "top": "520px", "edge": "22px", "width": "110px", "rot": "-6deg"},
        {"file": "sticker_5.png", "side": "right", "top": "65px", "edge": "18px", "width": "120px", "rot": "8deg"},
        {"file": "sticker_9.png", "side": "right", "top": "300px", "edge": "20px", "width": "105px", "rot": "-6deg"},
        {"file": "sticker_6.png", "side": "right", "top": "535px", "edge": "18px", "width": "105px", "rot": "9deg"},
    ],
    [
        {"file": "set2/retro_1.png", "side": "left", "top": "70px", "edge": "18px", "width": "120px", "rot": "-7deg"},
        {"file": "set2/retro_3.png", "side": "left", "top": "300px", "edge": "16px", "width": "120px", "rot": "6deg"},
        {"file": "set2/retro_7.png", "side": "left", "top": "520px", "edge": "20px", "width": "125px", "rot": "-5deg"},
        {"file": "set2/retro_2.png", "side": "right", "top": "65px", "edge": "18px", "width": "115px", "rot": "8deg"},
        {"file": "set2/retro_5.png", "side": "right", "top": "300px", "edge": "18px", "width": "120px", "rot": "-6deg"},
        {"file": "set2/retro_6.png", "side": "right", "top": "530px", "edge": "16px", "width": "130px", "rot": "5deg"},
    ],
]


APP_CSS = """
<style>
    /* Hide top Streamlit bar, Deploy button, menu, and sidebar */
    header[data-testid="stHeader"],
    [data-testid="stToolbar"],
    [data-testid="stDecoration"],
    [data-testid="stSidebar"],
    #MainMenu {
        display: none !important;
    }

    .stApp {
        background: radial-gradient(circle at 65% 20%, #15171e 0%, #0b0c10 60%, #070709 100%);
        color: #f8fafc;
    }
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }

    @keyframes fadeInUp {
        from { opacity: 0; transform: translateY(14px); }
        to { opacity: 1; transform: translateY(0); }
    }
    @keyframes shimmerSweep {
        0% { background-position: -600px 0; }
        100% { background-position: 600px 0; }
    }

    .skeleton-hero {
        border-radius: 18px;
        padding: 2rem;
        background: linear-gradient(90deg, #121318 25%, #1d1f27 50%, #121318 75%);
        background-size: 1200px 100%;
        animation: shimmerSweep 1.2s infinite linear;
        border: 1px dashed rgba(255, 255, 255, 0.2);
        min-height: 240px;
        margin-bottom: 1.2rem;
    }
    .skeleton-card {
        border-radius: 12px;
        height: 190px;
        background: linear-gradient(90deg, #121318 25%, #1d1f27 50%, #121318 75%);
        background-size: 1200px 100%;
        animation: shimmerSweep 1.2s infinite linear;
        border: 1px dashed rgba(255, 255, 255, 0.2);
    }
    .loader-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.4rem 0.95rem;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.2);
        color: #f8fafc;
        font-size: 0.84rem;
        font-weight: 600;
        margin-bottom: 1rem;
    }

    .hero-content {
        padding: 0.75rem 0.5rem;
        animation: fadeInUp 0.45s ease-out both;
    }
    .hero-layout {
        display: flex;
        align-items: center;
        gap: 1.5rem;
    }
    .hero-photo-box {
        width: 300px;
        min-width: 300px;
        height: 195px;
        border-radius: 12px;
        border: 1px dashed rgba(255, 255, 255, 0.25);
        background: rgba(255, 255, 255, 0.03);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        color: #64748b;
        font-size: 0.78rem;
        text-align: center;
        overflow: hidden;
    }
    .hero-photo-box img {
        width: 100%;
        height: 100%;
        object-fit: cover;
        object-position: top center;
        display: block;
    }
    button[kind="tertiary"] {
        border: none !important;
        background: transparent !important;
        box-shadow: none !important;
        color: #94a3b8 !important;
        font-size: 2rem !important;
        padding: 0.25rem !important;
    }
    button[kind="tertiary"]:hover {
        color: #ffffff !important;
        background: transparent !important;
    }
    .timeline-marker {
        display: flex;
        align-items: center;
        gap: 0.55rem;
        font-size: 0.85rem;
        font-weight: 600;
        color: #94a3b8;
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
        color: #94a3b8;
    }
    .hero-movie-title {
        font-size: 2rem;
        font-weight: 700;
        line-height: 1.15;
        color: #f8fafc;
        margin: 0;
    }
    .spec-badge {
        display: inline-block;
        padding: 0.14rem 0.5rem;
        margin-right: 0.35rem;
        border-radius: 4px;
        font-size: 0.7rem;
        font-weight: 600;
        border: 1px solid rgba(255, 255, 255, 0.2);
        color: #f8fafc;
        background: rgba(255, 255, 255, 0.04);
    }
    .hero-overview {
        color: #94a3b8;
        font-size: 0.94rem;
        line-height: 1.55;
        margin-top: 0.8rem;
        max-width: 600px;
    }

    .poster-wrap {
        animation: fadeInUp 0.45s ease-out both;
    }
    .poster-link {
        text-decoration: none !important;
        color: inherit !important;
        display: block;
    }
    .poster-num {
        font-size: 0.78rem;
        font-weight: 600;
        color: #94a3b8;
        margin-bottom: 0.35rem;
    }
    .poster-card {
        border-radius: 12px;
        padding: 0.75rem;
        height: 270px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        background: rgba(255, 255, 255, 0.025);
        border: 1px dashed rgba(255, 255, 255, 0.2);
        transition: transform 0.2s ease, border-color 0.2s ease;
        cursor: pointer;
    }
    .poster-photo-slot {
        width: 100%;
        height: 150px;
        border-radius: 8px;
        border: 1px dashed rgba(255, 255, 255, 0.18);
        background: rgba(255, 255, 255, 0.02);
        display: flex;
        align-items: center;
        justify-content: center;
        color: #64748b;
        font-size: 0.75rem;
        overflow: hidden;
        position: relative;
    }
    .poster-photo-slot img {
        width: 100%;
        height: 100%;
        object-fit: cover;
        object-position: top center;
        display: block;
    }
    .detail-photo-box {
        width: 100%;
        height: 360px;
        border-radius: 14px;
        border: 1px dashed rgba(255, 255, 255, 0.25);
        background: rgba(255, 255, 255, 0.03);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        color: #64748b;
        font-size: 0.9rem;
        overflow: hidden;
    }
    .side-sticker {
        position: fixed;
        pointer-events: none;
        user-select: none;
        z-index: 1;
        opacity: 0.92;
        filter: drop-shadow(0 10px 20px rgba(0, 0, 0, 0.65));
    }
    @media (max-width: 1440px) {
        .side-sticker {
            display: none;
        }
    }
    .poster-card:hover {
        transform: translateY(-4px);
        border-color: #f5c518;
    }
    .poster-card-active {
        border: 1.5px solid #f5c518;
    }
    .poster-tag {
        align-self: flex-end;
        font-size: 0.65rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        padding: 0.16rem 0.42rem;
        border-radius: 4px;
        border: 1px solid rgba(255, 255, 255, 0.2);
        color: #f8fafc;
    }
    .poster-title {
        font-size: 1rem;
        font-weight: 700;
        color: #f8fafc;
    }
    .poster-genres {
        font-size: 0.74rem;
        color: #94a3b8;
        margin-top: 0.25rem;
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


@st.cache_resource(show_spinner=False)
def _load_local_recommender() -> tuple[pd.DataFrame, Any] | None:
    """Load data/clean_movies.csv and fit a lightweight TF-IDF matrix when API is offline."""
    if not CLEAN_DATA_PATH.exists():
        return None
    df = pd.read_csv(CLEAN_DATA_PATH).fillna("")
    if df.empty or "title" not in df.columns:
        return None
    genres = (
        df["genres"].astype(str)
        if "genres" in df.columns
        else pd.Series("", index=df.index, dtype="str")
    )
    overview = (
        df["overview"].astype(str)
        if "overview" in df.columns
        else pd.Series("", index=df.index, dtype="str")
    )
    text = (genres + " ") * 2 + overview
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer

        vectorizer = TfidfVectorizer(
            stop_words="english",
            max_features=5000,
            ngram_range=(1, 2),
        )
        matrix = vectorizer.fit_transform(text)
        return df, matrix
    except ImportError:
        return df, list(text)


def _local_recommend(title: str, top_n: int = 5) -> dict[str, Any]:
    """Compute top_n recommendations directly from the local dataset."""
    loaded = _load_local_recommender()
    if loaded is None:
        raise RuntimeError("Local dataset data/clean_movies.csv is unavailable.")
    df, model_data = loaded
    lookup = df["title"].astype(str).str.strip().str.casefold()
    matches = df.index[lookup == title.strip().casefold()].tolist()
    if not matches:
        raise RuntimeError(f"Movie '{title}' not found.")
    idx = matches[0]

    if isinstance(model_data, list):
        # Pure-Python token overlap fallback if scikit-learn is not installed locally
        query_tokens = set(model_data[idx].lower().split())
        scores_list: list[tuple[int, float]] = []
        for i, doc in enumerate(model_data):
            if i == idx:
                continue
            doc_tokens = set(doc.lower().split())
            union = len(query_tokens | doc_tokens) or 1
            scores_list.append((i, len(query_tokens & doc_tokens) / union))
        scores_list.sort(key=lambda x: x[1], reverse=True)
    else:
        from sklearn.metrics.pairwise import cosine_similarity

        row_sims = cosine_similarity(model_data[idx : idx + 1], model_data).ravel()
        scores_list = [
            (i, float(s))
            for i, s in sorted(enumerate(row_sims), key=lambda x: x[1], reverse=True)
            if i != idx
        ]

    recs: list[dict[str, Any]] = []
    for rec_idx, score in scores_list[:top_n]:
        row = df.iloc[rec_idx]
        recs.append(
            {
                "title": str(row.get("title", "")),
                "genres": str(row.get("genres", "")),
                "overview": str(row.get("overview", "")),
                "match_score": round(float(score) * 100.0, 1),
            }
        )
    return {"movie": str(df.iloc[idx]["title"]), "recommendations": recs}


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


def _render_loading_animation() -> None:
    """Display an animated wireframe shimmer skeleton on initial load."""
    placeholder = st.empty()
    with placeholder.container():
        st.markdown(
            '<div class="loader-pill">Loading Movie Showcase...</div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="skeleton-hero"></div>', unsafe_allow_html=True)
        cols = st.columns(GRID_COLUMNS)
        for col in cols:
            with col:
                st.markdown('<div class="skeleton-card"></div>', unsafe_allow_html=True)
    time.sleep(0.6)
    placeholder.empty()


@st.cache_resource
def _get_reload_counter() -> dict[str, int]:
    """Track page-reload count across sessions to alternate sticker sets."""
    return {"count": 0}


@st.cache_data(show_spinner=False)
def _load_sticker_data_uri(filename: str) -> str:
    """Load a sticker (preferring lightweight WebP) as a base64 data URI."""
    raw_path = STICKER_DIR / filename
    webp_path = raw_path.with_suffix(".webp")
    if webp_path.exists():
        encoded = base64.b64encode(webp_path.read_bytes()).decode("ascii")
        return f"data:image/webp;base64,{encoded}"
    if raw_path.exists():
        encoded = base64.b64encode(raw_path.read_bytes()).decode("ascii")
        return f"data:image/png;base64,{encoded}"
    return ""


@st.cache_resource(show_spinner=False)
def _get_stickers_html(set_idx: int) -> str:
    """Pre-build and cache the full side-sticker HTML for instant page reloads."""
    n_sets = len(STICKER_SETS)
    for offset in range(n_sets):
        placements = STICKER_SETS[(set_idx + offset) % n_sets]
        tags: list[str] = []
        for item in placements:
            uri = _load_sticker_data_uri(item["file"])
            if not uri:
                continue
            side_prop = f'{item["side"]}: {item["edge"]};'
            style = (
                f'top: {item["top"]}; {side_prop} width: {item["width"]}; '
                f'transform: rotate({item["rot"]});'
            )
            tags.append(
                f'<img src="{uri}" class="side-sticker" style="{style}" '
                f'loading="eager" decoding="async" alt="" />'
            )
        if tags:
            return "".join(tags)
    return ""


def _render_side_stickers(set_idx: int) -> None:
    """Render pre-cached cinema stickers in the left and right page margins."""
    markup = _get_stickers_html(set_idx)
    if markup:
        st.markdown(markup, unsafe_allow_html=True)


def _get_poster_url(movie: dict[str, Any]) -> str:
    """Return a poster/image URL from a movie dict if present."""
    for key in ("poster_url", "image_url", "image", "poster", "backdrop_url"):
        val = movie.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def _render_hero_content(
    movie: dict[str, Any],
    index: int,
    section_label: str,
) -> None:
    """Render the featured movie details with poster/photo slot inside the hero box."""
    title = html.escape(str(movie.get("title", "Untitled")))
    genres = html.escape(str(movie.get("genres", "")).strip() or "Uncategorized")
    overview = html.escape(
        str(movie.get("overview", "")).strip() or "No plot overview available."
    )
    tag = html.escape(str(movie.get("tag", "MATCH")))
    poster_url = _get_poster_url(movie)
    score = movie.get("match_score")
    score_badge = (
        f'<span class="spec-badge">{float(score):.1f}% Match</span>'
        if score is not None
        else ""
    )
    photo_inner = (
        f'<img src="{html.escape(poster_url)}" alt="{title}" />'
        if poster_url
        else "<span>No Poster<br/>Available</span>"
    )

    st.markdown(
        f"""
        <div class="hero-content">
            <div class="hero-layout">
                <div class="hero-photo-box">{photo_inner}</div>
                <div style="flex: 1;">
                    <div class="timeline-marker">
                        <span class="timeline-dot"></span>
                        <span>{html.escape(section_label)} • Auto-advances every {AUTO_SLIDE_SECONDS}s</span>
                    </div>
                    <div class="hero-title-row">
                        <div class="hero-index">{index + 1:02d}</div>
                        <div>
                            <h1 class="hero-movie-title">{title}</h1>
                            <div style="margin-top: 0.45rem;">
                                <span class="spec-badge">{tag}</span>
                                {score_badge}
                                <span style="font-size:0.82rem; opacity:0.75;">{genres}</span>
                            </div>
                        </div>
                    </div>
                    <p class="hero-overview">{overview}</p>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_movie_grid(
    movies: list[dict[str, Any]],
    active_idx: int,
    query_name: str | None = None,
) -> None:
    """Render all movies in a clean clickable row-and-column grid (no buttons)."""
    for row_start in range(0, len(movies), GRID_COLUMNS):
        row_items = list(enumerate(movies))[row_start : row_start + GRID_COLUMNS]
        cols = st.columns(GRID_COLUMNS, gap="medium")
        for pos, (col, (idx, movie)) in enumerate(zip(cols, row_items)):
            title = html.escape(str(movie.get("title", "Untitled")))
            genres = html.escape(str(movie.get("genres", "")).strip() or "Uncategorized")
            score = movie.get("match_score")
            badge_text = (
                f"{float(score):.1f}% Match"
                if score is not None
                else str(movie.get("tag", "MATCH"))
            )
            is_active = idx == active_idx
            active_class = "poster-card-active" if is_active else ""
            delay = f"{0.05 * pos:.2f}s"

            params: dict[str, Any] = {"movie_idx": idx}
            if query_name:
                params["q"] = query_name
                params["n"] = len(movies)
            href = f"?{urlencode(params)}"

            poster_url = _get_poster_url(movie)
            photo_inner = (
                f'<img src="{html.escape(poster_url)}" alt="{title}" />'
                if poster_url
                else "<span>No Poster</span>"
            )

            with col:
                st.markdown(
                    f"""
                    <a href="{html.escape(href)}" target="_self" class="poster-link">
                        <div class="poster-wrap" style="animation-delay: {delay};">
                            <div class="poster-num">{idx + 1:02d} {'• Active' if is_active else ''}</div>
                            <div class="poster-card {active_class}">
                                <div class="poster-photo-slot">{photo_inner}</div>
                                <div style="display:flex; justify-content:space-between; align-items:flex-end; gap:0.5rem;">
                                    <div>
                                        <div class="poster-title">{title}</div>
                                        <div class="poster-genres">{genres}</div>
                                    </div>
                                    <span class="poster-tag">{html.escape(badge_text)}</span>
                                </div>
                            </div>
                        </div>
                    </a>
                    """,
                    unsafe_allow_html=True,
                )


def _render_movie_details_page(movie: dict[str, Any], idx: int) -> None:
    """Render the dedicated Movie Details page when a movie card is clicked."""
    if st.button("← Back to Dashboard", type="tertiary"):
        if "movie_idx" in st.query_params:
            del st.query_params["movie_idx"]
        st.rerun()

    title = str(movie.get("title", "Untitled"))
    genres = str(movie.get("genres", "")).strip() or "Uncategorized"
    match_score = movie.get("match_score")
    overview = str(movie.get("overview", "")).strip() or "No plot overview available."
    poster_url = _get_poster_url(movie)

    st.title(title)

    with st.container(border=True):
        photo_col, info_col = st.columns([1.2, 2.8], gap="large")
        with photo_col:
            if poster_url:
                st.image(poster_url, use_container_width=True)
            else:
                st.markdown(
                    '<div class="detail-photo-box">No Poster Available</div>',
                    unsafe_allow_html=True,
                )

        with info_col:
            c1, c2 = st.columns(2)
            c1.metric("Rank", f"#{idx + 1}")
            c2.metric(
                "Match Score",
                f"{float(match_score):.1f}%" if match_score is not None else "N/A",
            )

            st.divider()
            st.markdown(f"**Movie Name:** {title}")
            st.markdown(f"**Genres:** {genres}")
            st.markdown(f"**Overview:** {overview}")


def _render_hero_box(
    showcase_movies: list[dict[str, Any]],
    section_label: str,
) -> None:
    """"""
    count = len(showcase_movies)
    if count == 0:
        return

    if st.session_state.get("skip_next_auto"):
        st.session_state.skip_next_auto = False
    elif st.session_state.get("carousel_primed"):
        st.session_state.hero_idx = (st.session_state.hero_idx + 1) % count
    else:
        st.session_state.carousel_primed = True

    active_idx = st.session_state.hero_idx % count
    featured_movie = showcase_movies[active_idx]

    with st.container(border=True):
        left_col, body_col, right_col = st.columns(
            [0.6, 10.8, 0.6],
            vertical_alignment="center",
        )
        with left_col:
            if st.button(
                "‹",
                key="hero_prev",
                type="tertiary",
                use_container_width=True,
                help="Previous movie",
            ):
                st.session_state.hero_idx = (active_idx - 1) % count
                st.session_state.skip_next_auto = True
                st.rerun()
        with body_col:
            _render_hero_content(featured_movie, active_idx, section_label=section_label)
        with right_col:
            if st.button(
                "›",
                key="hero_next",
                type="tertiary",
                use_container_width=True,
                help="Next movie",
            ):
                st.session_state.hero_idx = (active_idx + 1) % count
                st.session_state.skip_next_auto = True
                st.rerun()


def main() -> None:
    """Render the Smart Movie Recommender dashboard."""
    st.set_page_config(
        page_title="Smart Movie Recommender",
        page_icon="🎬",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    if "sticker_set_idx" not in st.session_state:
        counter = _get_reload_counter()
        st.session_state.sticker_set_idx = counter["count"] % len(STICKER_SETS)
        counter["count"] += 1

    st.markdown(APP_CSS, unsafe_allow_html=True)
    _render_side_stickers(st.session_state.sticker_set_idx)

    if "hero_idx" not in st.session_state:
        st.session_state.hero_idx = 0
    if "has_loaded" not in st.session_state:
        st.session_state.has_loaded = False
    if "recommended_movies" not in st.session_state:
        st.session_state.recommended_movies = None
    if "recommended_for" not in st.session_state:
        st.session_state.recommended_for = None

    titles: list[str] = []
    use_local_fallback = False
    try:
        titles = fetch_titles()
    except (requests.RequestException, RuntimeError):
        use_local_fallback = True

    if use_local_fallback:
        loaded = _load_local_recommender()
        if loaded is None:
            st.error(
                f"Could not reach the backend API at `{API_BASE_URL}` and "
                "`data/clean_movies.csv` was not found."
            )
            return
        df_local, _ = loaded
        titles = sorted(df_local["title"].astype(str).str.strip().unique().tolist())

    if not titles:
        st.error("The movie list is empty.")
        return

    def _clean_recs(matched_movie: str, raw_recs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        seen: set[str] = {matched_movie.strip().lower()}
        cleaned: list[dict[str, Any]] = []
        for rec in raw_recs:
            rec_title = str(rec.get("title", "")).strip()
            key = rec_title.lower()
            if rec_title and key not in seen:
                seen.add(key)
                cleaned.append({**rec, "tag": "MATCH"})
        return cleaned

    # Only restore from query params when opening a movie card detail link
    qp_query = st.query_params.get("q")
    if (
        qp_query
        and "movie_idx" in st.query_params
        and st.session_state.recommended_movies is None
    ):
        try:
            qp_count = max(1, min(8, int(st.query_params.get("n", 5))))
        except ValueError:
            qp_count = 5
        try:
            res = (
                _local_recommend(qp_query, top_n=qp_count)
                if use_local_fallback
                else fetch_recommendations(qp_query, top_n=qp_count)
            )
            matched = str(res.get("movie", qp_query))
            st.session_state.recommended_movies = attach_posters(
                _clean_recs(matched, res.get("recommendations", []))
            )
            st.session_state.recommended_for = matched
        except (requests.RequestException, RuntimeError) as exc:
            st.error(str(exc))
            return

    # Keep the main dashboard URL free of ?q=/?n= so refreshing starts clean
    if "movie_idx" not in st.query_params:
        for param in ("q", "n"):
            if param in st.query_params:
                del st.query_params[param]

    showcase_movies = st.session_state.recommended_movies or []
    matched_name = st.session_state.recommended_for or ""
    section_label = f"Recommended for {matched_name}"
    grid_heading = f"Recommended Movies for {matched_name}"

    # Dedicated Movie Details page when a card is clicked
    if "movie_idx" in st.query_params:
        if not showcase_movies:
            st.info("No movie details available to display.")
            return
        try:
            detail_idx = int(st.query_params["movie_idx"]) % len(showcase_movies)
        except ValueError:
            detail_idx = 0
        _render_movie_details_page(showcase_movies[detail_idx], detail_idx)
        return

    if not showcase_movies:
        st.title("🎬 Smart Movie Recommender")
        st.caption("Select a movie below and click Recommend to discover similar titles.")
    else:
        if not st.session_state.has_loaded:
            _render_loading_animation()
            st.session_state.has_loaded = True

        @st.fragment(run_every=AUTO_SLIDE_SECONDS)
        def _auto_carousel_fragment() -> None:
            _render_hero_box(showcase_movies, section_label=section_label)

        _auto_carousel_fragment()

    # User input: 1) Movie name, 2) Count, 3) Recommend
    name_col, count_col, btn_col = st.columns([3.5, 1.3, 1.2], vertical_alignment="bottom")
    with name_col:
        user_movie = (
            st.selectbox(
                "Choose a movie name",
                options=titles,
                index=None,
                placeholder="Type to search (e.g. Butterfly, Goal, Traffic)...",
            )
            or ""
        )
    with count_col:
        top_n = st.number_input(
            "Recommended count",
            min_value=1,
            max_value=8,
            value=5,
            step=1,
        )
    with btn_col:
        recommend_clicked = st.button(
            "Recommend",
            type="primary",
            use_container_width=True,
        )

    if recommend_clicked:
        cleaned_movie = user_movie.strip()
        if not cleaned_movie:
            st.warning("Please select a movie name.")
        else:
            try:
                with st.spinner(f"Finding top {top_n} matches for '{cleaned_movie}'..."):
                    result = (
                        _local_recommend(cleaned_movie, top_n=top_n)
                        if use_local_fallback
                        else fetch_recommendations(cleaned_movie, top_n=top_n)
                    )
            except requests.RequestException as exc:
                st.error(f"Connection error while fetching recommendations: {exc}")
                return
            except RuntimeError as exc:
                st.error(str(exc))
                return

            matched_movie = str(result.get("movie", cleaned_movie))
            recommendations = _clean_recs(matched_movie, result.get("recommendations", []))

            if not recommendations:
                st.info(f"No recommendations found for **{matched_movie}**.")
            else:
                with st.spinner("Fetching movie posters..."):
                    recommendations = attach_posters(recommendations)
                st.session_state.recommended_movies = recommendations
                st.session_state.recommended_for = matched_movie
                st.session_state.hero_idx = 0
                st.session_state.skip_next_auto = True
                st.rerun()

    if len(showcase_movies) > 1:
        st.divider()
        st.markdown(f"#### {grid_heading}")
        _render_movie_grid(
            showcase_movies,
            st.session_state.hero_idx % len(showcase_movies),
            query_name=st.session_state.recommended_for,
        )


if __name__ == "__main__":
    main()
