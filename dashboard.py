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

# Curated Top 5 showcase movies used on initial load when the API is offline
# or before a live recommendation query is run.
TOP_5_SHOWCASE: list[dict[str, Any]] = [
    {
        "title": "Kong: Skull Island",
        "genres": "Action Adventure Fantasy",
        "overview": (
            "Explore the mysterious and dangerous home of the king of the apes as a "
            "team of explorers ventures deep inside the treacherous, primordial island."
        ),
        "match_score": 96.4,
        "rating": 4.5,
        "accent": "#d97706",
        "bg_start": "#2b1810",
        "bg_end": "#0d0b0a",
        "tag": "IMAX 3D",
    },
    {
        "title": "Avatar",
        "genres": "Action Adventure Fantasy Science Fiction",
        "overview": (
            "In the 22nd century, a paraplegic Marine is dispatched to the moon Pandora "
            "on a unique mission, but becomes torn between following orders and protecting an alien civilization."
        ),
        "match_score": 94.8,
        "rating": 4.8,
        "accent": "#0ea5e9",
        "bg_start": "#0c2438",
        "bg_end": "#090d14",
        "tag": "3D",
    },
    {
        "title": "Inception",
        "genres": "Action Thriller Science Fiction Mystery Adventure",
        "overview": (
            "Cobb, a skilled thief who commits corporate espionage by infiltrating the "
            "subconscious of his targets is offered a chance to regain his old life."
        ),
        "match_score": 93.2,
        "rating": 4.9,
        "accent": "#3b82f6",
        "bg_start": "#111c33",
        "bg_end": "#090b10",
        "tag": "IMAX",
    },
    {
        "title": "Iron Man",
        "genres": "Action Science Fiction Adventure",
        "overview": (
            "After being held captive in an Afghan cave, billionaire engineer Tony Stark "
            "creates a unique weaponized suit of armor to fight evil."
        ),
        "match_score": 91.5,
        "rating": 4.7,
        "accent": "#ef4444",
        "bg_start": "#301114",
        "bg_end": "#0c090a",
        "tag": "DOLBY",
    },
    {
        "title": "The Dark Knight",
        "genres": "Action Crime Drama Thriller",
        "overview": (
            "Batman raises the stakes in his war on crime with the help of Lt. Jim Gordon "
            "and District Attorney Harvey Dent to dismantle the remaining criminal organizations."
        ),
        "match_score": 95.1,
        "rating": 4.9,
        "accent": "#f59e0b",
        "bg_start": "#1e1b29",
        "bg_end": "#08080c",
        "tag": "IMAX",
    },
]

SAMPLE_RECOMMENDATIONS: dict[str, list[dict[str, Any]]] = {
    "Kong: Skull Island": [
        {
            "title": "Godzilla",
            "genres": "Action Drama Science Fiction",
            "overview": "Ford Brody, a Navy bomb expert, has just reunited with his family in San Francisco when he is forced to go to Japan to help his estranged father.",
            "match_score": 56.4,
        },
        {
            "title": "Jurassic World",
            "genres": "Action Adventure Science Fiction Thriller",
            "overview": "Twenty-two years after the events of Jurassic Park, Isla Nublar now features a fully functioning dinosaur theme park.",
            "match_score": 49.6,
        },
        {
            "title": "Pacific Rim",
            "genres": "Action Science Fiction Adventure",
            "overview": "Using massive piloted robots to combat the alien threat, earth's survivors take the fight to the invading Kaiju.",
            "match_score": 44.2,
        },
        {
            "title": "King Kong",
            "genres": "Adventure Drama Action",
            "overview": "In 1933 New York, an overly ambitious movie producer coerces his cast and hired ship crew to travel to mysterious Skull Island.",
            "match_score": 41.8,
        },
        {
            "title": "Rampage",
            "genres": "Action Adventure Science Fiction",
            "overview": "When three different animals become infected with a dangerous pathogen, a primatologist and a geneticist team up to stop them.",
            "match_score": 38.5,
        },
    ],
    "Avatar": [
        {
            "title": "Guardians of the Galaxy",
            "genres": "Action Science Fiction Adventure",
            "overview": "Light years from Earth, 26 years after being abducted, Peter Quill finds himself the prime target of a manhunt.",
            "match_score": 52.4,
        },
        {
            "title": "John Carter",
            "genres": "Action Adventure Science Fiction",
            "overview": "John Carter is a war-weary, former military captain who's inexplicably transported to the mysterious and exotic planet of Barsoom.",
            "match_score": 47.9,
        },
        {
            "title": "Star Trek Into Darkness",
            "genres": "Action Adventure Science Fiction",
            "overview": "When the crew of the Enterprise is called back home, they find an unstoppable force of terror from within their own organization.",
            "match_score": 43.1,
        },
        {
            "title": "Dune",
            "genres": "Science Fiction Adventure",
            "overview": "Paul Atreides, a brilliant and gifted young man born into a great destiny beyond his understanding, must travel to the most dangerous planet.",
            "match_score": 39.6,
        },
        {
            "title": "Valerian and the City of a Thousand Planets",
            "genres": "Adventure Science Fiction Action",
            "overview": "In the 28th century, Valerian and Laureline are special operatives charged with keeping order throughout the human territories.",
            "match_score": 36.2,
        },
    ],
    "Inception": [
        {
            "title": "Interstellar",
            "genres": "Adventure Drama Science Fiction",
            "overview": "The adventures of a group of explorers who make use of a newly discovered wormhole to surpass the limitations on human space travel.",
            "match_score": 58.1,
        },
        {
            "title": "Shutter Island",
            "genres": "Drama Thriller Mystery",
            "overview": "World War II soldier-turned-U.S. Marshal Teddy Daniels investigates the disappearance of a patient from a hospital for the criminally insane.",
            "match_score": 46.7,
        },
        {
            "title": "The Prestige",
            "genres": "Drama Mystery Thriller",
            "overview": "A mysterious story of two magicians whose intense rivalry leads them on a life-long battle for supremacy.",
            "match_score": 43.5,
        },
        {
            "title": "Memento",
            "genres": "Mystery Thriller",
            "overview": "Leonard Shelby is tracking down the man who raped and murdered his wife, while suffering from short-term memory loss.",
            "match_score": 40.9,
        },
        {
            "title": "Tenet",
            "genres": "Action Thriller Science Fiction",
            "overview": "Armed with only one word—Tenet—and fighting for the survival of the entire world, a Protagonist journeys through a twilight world.",
            "match_score": 38.4,
        },
    ],
    "Iron Man": [
        {
            "title": "The Avengers",
            "genres": "Science Fiction Action Adventure",
            "overview": "When an unexpected enemy emerges and threatens global safety and security, Nick Fury recruits a team of heroes.",
            "match_score": 61.3,
        },
        {
            "title": "Iron Man 2",
            "genres": "Adventure Action Science Fiction",
            "overview": "With the world now aware of his dual life as the armored superhero Iron Man, billionaire inventor Tony Stark faces pressure from the government.",
            "match_score": 57.8,
        },
        {
            "title": "Captain America: The First Avenger",
            "genres": "Action Adventure Science Fiction",
            "overview": "Predominantly set during World War II, Steve Rogers is a sickly man from Brooklyn who's transformed into super-soldier Captain America.",
            "match_score": 49.2,
        },
        {
            "title": "Doctor Strange",
            "genres": "Action Adventure Fantasy Science Fiction",
            "overview": "After his career is destroyed, a brilliant but arrogant surgeon gets a new lease on life when a sorcerer trains him.",
            "match_score": 44.0,
        },
        {
            "title": "Thor",
            "genres": "Fantasy Action Adventure",
            "overview": "Against his father Odin's will, The Mighty Thor—a powerful but arrogant warrior god—recklessly reignites an ancient war.",
            "match_score": 40.5,
        },
    ],
    "The Dark Knight": [
        {
            "title": "The Dark Knight Rises",
            "genres": "Action Crime Drama Thriller",
            "overview": "Following the death of District Attorney Harvey Dent, Batman assumes responsibility for Dent's crimes.",
            "match_score": 48.2,
        },
        {
            "title": "Batman Begins",
            "genres": "Action Crime Drama",
            "overview": "Driven by tragedy, billionaire Bruce Wayne dedicates his life to uncovering and defeating corruption in Gotham City.",
            "match_score": 41.7,
        },
        {
            "title": "Batman Returns",
            "genres": "Action Fantasy",
            "overview": "Having defeated the Joker, Batman now faces the Penguin—a warped and deformed individual intent on taking over Gotham.",
            "match_score": 33.4,
        },
        {
            "title": "Sin City",
            "genres": "Action Thriller Crime",
            "overview": "Welcome to Sin City. This town beckons to the tough, the corrupt, the brokenhearted.",
            "match_score": 28.9,
        },
        {
            "title": "V for Vendetta",
            "genres": "Action Thriller Fantasy",
            "overview": "In a future British tyranny, a shadowy freedom fighter plots to overthrow it with the help of a young woman.",
            "match_score": 26.1,
        },
    ],
}

CINEMATIC_CSS = """
<style>
    /* Global dark cinema canvas */
    .stApp {
        background: radial-gradient(circle at 65% 20%, #1c1816 0%, #0b0b0f 55%, #060608 100%);
        color: #f8fafc;
    }
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }
    [data-testid="stSidebar"] {
        background-color: #0d0e13;
        border-right: 1px solid rgba(255, 255, 255, 0.07);
    }

    /* Keyframe animations */
    @keyframes fadeInUp {
        from {
            opacity: 0;
            transform: translateY(18px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    @keyframes shimmerSweep {
        0% { background-position: -600px 0; }
        100% { background-position: 600px 0; }
    }
    @keyframes pulseGlow {
        0%, 100% { box-shadow: 0 0 0 0 rgba(245, 197, 24, 0.35); }
        50% { box-shadow: 0 0 24px 4px rgba(245, 197, 24, 0.25); }
    }

    /* Loading skeleton */
    .skeleton-hero {
        border-radius: 18px;
        padding: 2rem;
        background: linear-gradient(90deg, #121318 25%, #1d1f27 50%, #121318 75%);
        background-size: 1200px 100%;
        animation: shimmerSweep 1.3s infinite linear;
        border: 1px solid rgba(255, 255, 255, 0.08);
        min-height: 290px;
        margin-bottom: 1.2rem;
    }
    .skeleton-card {
        border-radius: 12px;
        height: 210px;
        background: linear-gradient(90deg, #121318 25%, #1d1f27 50%, #121318 75%);
        background-size: 1200px 100%;
        animation: shimmerSweep 1.3s infinite linear;
        border: 1px solid rgba(255, 255, 255, 0.07);
    }
    .loader-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.55rem;
        padding: 0.45rem 1rem;
        border-radius: 999px;
        background: rgba(245, 197, 24, 0.12);
        border: 1px solid rgba(245, 197, 24, 0.4);
        color: #f5c518;
        font-size: 0.85rem;
        font-weight: 600;
        animation: pulseGlow 1.5s infinite;
        margin-bottom: 1rem;
    }

    /* Top navbar */
    .top-nav {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.4rem 0 1.2rem 0;
        border-bottom: 1px solid rgba(255, 255, 255, 0.07);
        margin-bottom: 1.4rem;
        animation: fadeInUp 0.45s ease-out both;
    }
    .brand-logo {
        font-size: 1.45rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        color: #ffffff;
    }
    .brand-logo span {
        color: #f5c518;
    }
    .nav-meta {
        font-size: 0.85rem;
        color: #cbd5e1;
        display: flex;
        align-items: center;
        gap: 0.75rem;
    }
    .status-pill {
        padding: 0.25rem 0.75rem;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 600;
        border: 1px solid rgba(255, 255, 255, 0.18);
        background: rgba(255, 255, 255, 0.06);
    }

    /* Hero section */
    .hero-stage {
        position: relative;
        border-radius: 20px;
        padding: 2rem 2.2rem;
        border: 1px solid rgba(255, 255, 255, 0.1);
        overflow: hidden;
        animation: fadeInUp 0.55s ease-out both;
        margin-bottom: 1rem;
    }
    .timeline-marker {
        display: flex;
        align-items: center;
        gap: 0.55rem;
        font-size: 0.88rem;
        font-weight: 600;
        color: #e2e8f0;
        margin-bottom: 0.6rem;
    }
    .timeline-dot {
        width: 9px;
        height: 9px;
        border-radius: 50%;
        background: #ffffff;
        box-shadow: 0 0 10px rgba(255, 255, 255, 0.8);
    }
    .hero-title-row {
        display: flex;
        align-items: flex-start;
        gap: 1rem;
        margin-bottom: 0.65rem;
    }
    .hero-index {
        font-size: 3.4rem;
        font-weight: 200;
        line-height: 0.95;
        color: rgba(255, 255, 255, 0.92);
        letter-spacing: -0.04em;
    }
    .hero-movie-title {
        font-size: 2.05rem;
        font-weight: 700;
        line-height: 1.12;
        color: #ffffff;
        margin: 0;
    }
    .stars-row {
        color: #f5c518;
        font-size: 0.95rem;
        letter-spacing: 0.1em;
        margin-right: 0.6rem;
    }
    .spec-badge {
        display: inline-block;
        padding: 0.14rem 0.5rem;
        margin-left: 0.3rem;
        border-radius: 4px;
        font-size: 0.7rem;
        font-weight: 600;
        border: 1px solid rgba(255, 255, 255, 0.28);
        color: #e2e8f0;
        background: rgba(255, 255, 255, 0.05);
    }
    .hero-overview {
        color: #cbd5e1;
        font-size: 0.95rem;
        line-height: 1.55;
        margin-top: 0.85rem;
        max-width: 560px;
    }

    /* Top 5 poster cards */
    .poster-wrap {
        animation: fadeInUp 0.65s ease-out both;
    }
    .poster-num {
        font-size: 0.8rem;
        font-weight: 600;
        color: #94a3b8;
        margin-bottom: 0.35rem;
        display: flex;
        align-items: center;
        gap: 0.4rem;
    }
    .poster-num-active {
        color: #f5c518;
    }
    .poster-card {
        position: relative;
        border-radius: 12px;
        padding: 1rem 0.85rem;
        height: 220px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        border: 1px solid rgba(255, 255, 255, 0.12);
        transition: transform 0.25s ease, border-color 0.25s ease, box-shadow 0.25s ease;
        overflow: hidden;
    }
    .poster-card:hover {
        transform: translateY(-5px);
        border-color: rgba(245, 197, 24, 0.65);
        box-shadow: 0 12px 28px rgba(0, 0, 0, 0.55);
    }
    .poster-card-active {
        border: 1.5px solid #f5c518;
        box-shadow: 0 10px 26px rgba(245, 197, 24, 0.2);
    }
    .poster-tag {
        align-self: flex-end;
        font-size: 0.65rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        padding: 0.18rem 0.45rem;
        border-radius: 4px;
        background: rgba(0, 0, 0, 0.45);
        border: 1px solid rgba(255, 255, 255, 0.2);
        color: #f8fafc;
    }
    .poster-title {
        font-size: 1.02rem;
        font-weight: 800;
        line-height: 1.2;
        color: #ffffff;
        text-transform: uppercase;
        letter-spacing: 0.03em;
        text-shadow: 0 2px 10px rgba(0, 0, 0, 0.8);
    }
    .poster-genres {
        font-size: 0.72rem;
        color: #cbd5e1;
        margin-top: 0.25rem;
    }
    .genre-pill {
        display: inline-block;
        padding: 0.18rem 0.55rem;
        margin: 0.15rem 0.28rem 0.15rem 0;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 500;
        background-color: rgba(245, 197, 24, 0.12);
        color: #fbbf24;
        border: 1px solid rgba(245, 197, 24, 0.3);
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
        return '<span class="genre-pill">Feature</span>'
    return "".join(f'<span class="genre-pill">{html.escape(token)}</span>' for token in tokens)


def _render_loading_animation() -> None:
    """Display an animated cinematic shimmer skeleton on initial load."""
    placeholder = st.empty()
    with placeholder.container():
        st.markdown(
            '<div class="loader-pill">🎬 Loading Top 5 Movie Showcase...</div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="skeleton-hero"></div>', unsafe_allow_html=True)
        cols = st.columns(5)
        for col in cols:
            with col:
                st.markdown('<div class="skeleton-card"></div>', unsafe_allow_html=True)
    time.sleep(0.75)
    placeholder.empty()


def _render_hero(movie: dict[str, Any], index: int) -> None:
    """Render the cinematic featured movie hero banner."""
    title = html.escape(str(movie.get("title", "Untitled")))
    genres = str(movie.get("genres", "")).strip()
    overview = html.escape(
        str(movie.get("overview", "")).strip() or "No plot overview available."
    )
    accent = str(movie.get("accent", "#f5c518"))
    bg_start = str(movie.get("bg_start", "#241914"))
    bg_end = str(movie.get("bg_end", "#090a0f"))
    tag = html.escape(str(movie.get("tag", "HD")))
    score = float(movie.get("match_score", 92.0))
    idx_label = f"{index + 1:02d}"

    genre_display = html.escape(", ".join(genres.split()[:3])) or "Cinema"

    st.markdown(
        f"""
        <div class="hero-stage" style="background: linear-gradient(120deg, {bg_start} 0%, {bg_end} 75%);">
            <div class="timeline-marker">
                <span class="timeline-dot"></span>
                <span>Top 5 Showcase</span>
            </div>
            <div class="hero-title-row">
                <div class="hero-index">{idx_label}</div>
                <div>
                    <h1 class="hero-movie-title">{title}</h1>
                    <div style="margin-top: 0.45rem;">
                        <span class="stars-row">★★★★★</span>
                        <span style="color:#cbd5e1; font-size:0.82rem;">Genre: {genre_display}</span>
                        <span class="spec-badge">{tag}</span>
                        <span class="spec-badge" style="border-color:{accent}; color:{accent};">{score:.1f}% Match</span>
                    </div>
                </div>
            </div>
            <p class="hero-overview">{overview}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_top5_strip(movies: list[dict[str, Any]], active_idx: int) -> None:
    """Render the remaining Top 5 poster cards (excluding the active hero movie)."""
    other_movies = [(idx, movie) for idx, movie in enumerate(movies) if idx != active_idx]
    cols = st.columns(len(other_movies), gap="medium")
    for pos, (col, (idx, movie)) in enumerate(zip(cols, other_movies)):
        title = html.escape(str(movie.get("title", "Untitled")))
        genres = html.escape(" · ".join(str(movie.get("genres", "")).split()[:2]) or "Cinema")
        accent = str(movie.get("accent", "#f5c518"))
        bg_start = str(movie.get("bg_start", "#1b1d26"))
        bg_end = str(movie.get("bg_end", "#090a0f"))
        tag = html.escape(str(movie.get("tag", "HD")))
        delay = f"{0.08 * pos:.2f}s"

        with col:
            st.markdown(
                f"""
                <div class="poster-wrap" style="animation-delay: {delay};">
                    <div class="poster-num">{idx + 1:02d}</div>
                    <div class="poster-card" style="background: radial-gradient(circle at 30% 20%, {accent}44 0%, {bg_start} 55%, {bg_end} 100%);">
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
            if st.button(
                f"Select {idx + 1:02d}",
                key=f"select_top_{idx}",
                use_container_width=True,
            ):
                st.session_state.hero_idx = idx
                st.rerun()


def _render_recommendation_card(rank: int, movie: dict[str, Any]) -> None:
    """Render a bordered recommendation card with match score metric."""
    title = str(movie.get("title", "Untitled"))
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
    """Render sidebar controls and return (top_n, preview_mode)."""
    with st.sidebar:
        st.header("Recommender Controls")
        if api_online:
            st.success(f"API Connected ({title_count:,} movies)")
        else:
            st.warning("API Offline (`127.0.0.1:8000`)")

        top_n = st.slider(
            "Recommendations count",
            min_value=1,
            max_value=20,
            value=5,
            step=1,
        )
        preview_mode = st.toggle(
            "Preview with sample data",
            value=not api_online,
            help="Uses built-in sample data when the FastAPI backend is offline.",
        )

        if st.button("Replay Loading Animation", use_container_width=True):
            st.session_state.has_loaded = False
            st.rerun()

        if st.button("Refresh Movie List", use_container_width=True):
            fetch_titles.clear()
            st.rerun()

        st.divider()
        st.caption("TF-IDF + Cosine Similarity (2x genre weight) • FastAPI & Streamlit")

    return top_n, preview_mode


def main() -> None:
    """Render the cinematic Smart Movie Recommender dashboard."""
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

    # Initial cinematic loading animation
    if not st.session_state.has_loaded:
        _render_loading_animation()
        st.session_state.has_loaded = True

    titles: list[str] = []
    api_error: str | None = None
    try:
        titles = fetch_titles()
    except requests.RequestException as exc:
        api_error = f"Could not reach API at `{API_BASE_URL}` ({exc})"
    except RuntimeError as exc:
        api_error = str(exc)

    api_online = api_error is None
    top_n, preview_mode = _render_sidebar(api_online=api_online, title_count=len(titles))

    status_label = (
        f"Live API • {len(titles):,} Titles" if api_online else "Showcase Preview Mode"
    )
    st.markdown(
        f"""
        <div class="top-nav">
            <div class="brand-logo">Cine<span>Match</span></div>
            <div class="nav-meta">
                <span class="status-pill">{status_label}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if api_error and not preview_mode:
        st.error(api_error)

    # Top 5 initial showcase
    showcase_movies = TOP_5_SHOWCASE
    active_idx = st.session_state.hero_idx % len(showcase_movies)
    featured_movie = showcase_movies[active_idx]

    _render_hero(featured_movie, active_idx)

    # Hero action bar (< > carousel controls + Find Similar CTA)
    prev_col, next_col, cta_col, spacer_col = st.columns([0.8, 0.8, 2.2, 5.2])
    with prev_col:
        if st.button("◀", key="hero_prev", use_container_width=True, help="Previous movie"):
            st.session_state.hero_idx = (active_idx - 1) % len(showcase_movies)
            st.rerun()
    with next_col:
        if st.button("▶", key="hero_next", use_container_width=True, help="Next movie"):
            st.session_state.hero_idx = (active_idx + 1) % len(showcase_movies)
            st.rerun()
    with cta_col:
        find_similar_hero = st.button(
            f"Find Similar to #{active_idx + 1:02d}",
            type="primary",
            use_container_width=True,
        )

    st.markdown("#### Top 5 Featured Movies")
    _render_top5_strip(showcase_movies, active_idx)

    st.divider()

    # Searchable All-Movies Recommender section (deduplicated)
    raw_titles = (
        titles
        if (api_online and titles)
        else [m["title"] for m in showcase_movies]
    )
    available_titles = list(dict.fromkeys(t.strip() for t in raw_titles if t and t.strip()))
    search_col, btn_col = st.columns([4, 1.3], vertical_alignment="bottom")
    with search_col:
        selected_title = st.selectbox(
            "All Movies — Search any title for recommendations",
            options=available_titles,
            index=0,
        )
    with btn_col:
        recommend_clicked = st.button(
            "Recommend",
            type="primary",
            use_container_width=True,
        )

    target_title: str | None = None
    if find_similar_hero:
        target_title = featured_movie["title"]
    elif recommend_clicked and selected_title:
        target_title = selected_title

    if target_title:
        if not api_online and preview_mode:
            with st.spinner(f"Matching movies similar to '{target_title}'..."):
                time.sleep(0.35)
            recs = SAMPLE_RECOMMENDATIONS.get(
                target_title, SAMPLE_RECOMMENDATIONS["The Dark Knight"]
            )[:top_n]
            result = {"movie": target_title, "recommendations": recs}
        elif api_error:
            st.error(api_error)
            return
        else:
            try:
                with st.spinner(f"Finding top {top_n} matches for '{target_title}'..."):
                    result = fetch_recommendations(target_title, top_n=top_n)
            except requests.RequestException as exc:
                st.error(f"Connection error while fetching recommendations: {exc}")
                return
            except RuntimeError as exc:
                st.error(str(exc))
                return

        matched_movie = result.get("movie", target_title)
        raw_recommendations = result.get("recommendations", [])

        # Deduplicate recommendations and exclude the queried movie itself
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
