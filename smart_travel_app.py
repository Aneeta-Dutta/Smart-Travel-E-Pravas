"""
SmartTravel — E-Pravas  ·  Real-World Navigation & Safety Platform
PM SHRI Kendriya Vidyalaya AFS Bagdogra
"""
import streamlit as st
import pandas as pd
import datetime, math, base64, os, tempfile, uuid
import requests
from heapq import heappush, heappop
from geopy.geocoders import Nominatim
from geopy.distance import geodesic
import folium
from folium import plugins
import plotly.express as px
import plotly.graph_objects as go
from gtts import gTTS
from streamlit_folium import st_folium

try:
    from streamlit_js_eval import get_geolocation
    HAS_GEO = True
except ImportError:
    HAS_GEO = False

from streamlit_option_menu import option_menu

from safety_module import (
    DANGER_ZONES, POLICE_STATIONS, STREET_LIGHTS, CRIME_POINTS,
    compute_safety_score, color_for_score,
    nearest_police_station, get_route_safety_details,
)
from theme_manager import get_season_label

# ─────────────────────────────────────────────────────────────────────────────
#  PAGE CONFIG
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="SmartTravel · E-Pravas",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────────────────────
#  DESIGN SYSTEM — glassmorphism dark palette
#
#  Base bg          #06090F
#  Glass surfaces   rgba(22,27,34,0.55–0.70) + backdrop-filter:blur()
#  Text scale       #F0F6FC → #C9D1D9 → #8B949E → #6E7681 → #484F58
#  Accent           #4493F8  #3FB950  #E3B341  #F85149  #F0883E
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap');

*, *::before, *::after { box-sizing: border-box; margin: 0; }
html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
    -webkit-font-smoothing: antialiased;
}

/* ── PAGE ── */
.stApp { background: #06090F !important; }
#MainMenu, footer, header { visibility: hidden; }
.stDeployButton { display: none !important; }
[data-testid="stDecoration"] { display: none !important; }
.main .block-container {
    padding: 1.5rem 2rem 3rem !important;
    max-width: 1400px;
    position: relative;
    z-index: 1;
}

/* ── BACKGROUND ORB ANIMATION ── */
@keyframes orbFloat {
    0%,100% { transform: translate(0,0) scale(1.00); }
    33%     { transform: translate( 40px,-28px) scale(1.04); }
    66%     { transform: translate(-20px, 18px) scale(0.97); }
}
.bg-orb {
    position: fixed; border-radius: 50%;
    pointer-events: none; z-index: 0;
}

/* ── SIDEBAR ── */
[data-testid="stSidebar"] {
    background: rgba(1,4,9,0.80) !important;
    backdrop-filter: blur(32px) !important;
    -webkit-backdrop-filter: blur(32px) !important;
    border-right: 1px solid rgba(255,255,255,0.06) !important;
    box-shadow: 4px 0 40px rgba(0,0,0,0.7) !important;
}
[data-testid="stSidebar"] > div:first-child { padding: 1.25rem 1rem !important; }
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] label  { color: #8B949E !important; font-size: 0.84rem !important; }
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] strong { color: #F0F6FC !important; }
[data-testid="stSidebar"] hr    { border-color: rgba(255,255,255,0.06) !important; margin: 12px 0 !important; }
[data-testid="stSidebar"] .stRadio label {
    padding: 9px 12px !important; border-radius: 8px !important;
    cursor: pointer !important; transition: background 0.12s, color 0.12s !important;
    width: 100% !important; color: #8B949E !important;
    border-left: 3px solid transparent !important;
}
[data-testid="stSidebar"] .stRadio label:hover {
    background: rgba(68,147,248,0.08) !important; color: #C9D1D9 !important;
}
[data-testid="stSidebar"] [data-testid="metric-container"] {
    background: rgba(255,255,255,0.04) !important;
    backdrop-filter: blur(12px) !important;
    -webkit-backdrop-filter: blur(12px) !important;
    border: 1px solid rgba(255,255,255,0.07) !important;
    border-radius: 10px !important;
    padding: 12px 14px !important;
}
[data-testid="stSidebar"] [data-testid="stMetricValue"] { color: #F0F6FC !important; font-size: 1.15rem !important; font-weight: 700 !important; }
[data-testid="stSidebar"] [data-testid="stMetricLabel"] p {
    color: #484F58 !important; font-size: 0.64rem !important;
    text-transform: uppercase !important; letter-spacing: 0.09em !important; font-weight: 700 !important;
}
[data-testid="stSidebar"] .stToggle p { color: #8B949E !important; }

/* ── METRICS (main area) ── */
[data-testid="metric-container"] {
    background: rgba(22,27,34,0.55) !important;
    backdrop-filter: blur(20px) !important;
    -webkit-backdrop-filter: blur(20px) !important;
    border: 1px solid rgba(255,255,255,0.07) !important;
    border-radius: 14px !important; padding: 20px 22px !important;
    box-shadow: 0 8px 32px rgba(0,0,0,0.4),
                inset 0 1px 0 rgba(255,255,255,0.04) !important;
    transition: border-color 0.2s, transform 0.2s, box-shadow 0.2s !important;
}
[data-testid="metric-container"]:hover {
    border-color: rgba(68,147,248,0.28) !important;
    box-shadow: 0 12px 40px rgba(0,0,0,0.5),
                0 0 0 1px rgba(68,147,248,0.12),
                inset 0 1px 0 rgba(255,255,255,0.06) !important;
    transform: translateY(-2px) !important;
}
[data-testid="stMetricLabel"] p {
    color: #6E7681 !important; font-size: 0.68rem !important; font-weight: 700 !important;
    text-transform: uppercase !important; letter-spacing: 0.09em !important;
}
[data-testid="stMetricValue"] { color: #F0F6FC !important; font-size: 1.9rem !important; font-weight: 800 !important; }
[data-testid="stMetricDelta"] { font-size: 0.78rem !important; }

/* ── BUTTONS ── */
.stButton > button {
    border-radius: 8px !important; font-weight: 600 !important;
    font-size: 0.855rem !important; padding: 0.56rem 1.2rem !important;
    transition: all 0.15s ease !important; cursor: pointer !important;
    letter-spacing: 0.01em !important;
    backdrop-filter: blur(12px) !important;
    -webkit-backdrop-filter: blur(12px) !important;
}
.stButton > button[kind="primary"] {
    background: linear-gradient(160deg, rgba(46,160,67,0.88) 0%, rgba(35,134,54,0.88) 100%) !important;
    border: 1px solid rgba(63,185,80,0.4) !important; color: #FFFFFF !important;
    box-shadow: 0 4px 16px rgba(46,160,67,0.3),
                inset 0 1px 0 rgba(255,255,255,0.12) !important;
}
.stButton > button[kind="primary"]:hover {
    background: linear-gradient(160deg, rgba(63,185,80,0.92) 0%, rgba(46,160,67,0.92) 100%) !important;
    box-shadow: 0 0 0 3px rgba(63,185,80,0.20),
                0 8px 24px rgba(46,160,67,0.4),
                inset 0 1px 0 rgba(255,255,255,0.15) !important;
    transform: translateY(-1px) !important;
}
.stButton > button:not([kind="primary"]) {
    background: rgba(33,38,45,0.65) !important;
    border: 1px solid rgba(255,255,255,0.08) !important;
    color: #C9D1D9 !important;
}
.stButton > button:not([kind="primary"]):hover {
    background: rgba(48,54,61,0.80) !important;
    border-color: rgba(68,147,248,0.30) !important;
    color: #F0F6FC !important; transform: translateY(-1px) !important;
    box-shadow: 0 0 0 3px rgba(68,147,248,0.10),
                0 4px 16px rgba(0,0,0,0.3) !important;
}

/* ── TEXT INPUTS ── */
.stTextInput input, .stTextArea textarea {
    background: rgba(13,17,23,0.72) !important;
    backdrop-filter: blur(12px) !important;
    -webkit-backdrop-filter: blur(12px) !important;
    border: 1px solid rgba(255,255,255,0.08) !important;
    border-radius: 8px !important; font-size: 0.875rem !important;
    color: #F0F6FC !important; transition: border-color 0.15s, box-shadow 0.15s !important;
    line-height: 1.5 !important;
}
.stTextInput input:focus, .stTextArea textarea:focus {
    border-color: rgba(68,147,248,0.55) !important;
    box-shadow: 0 0 0 3px rgba(68,147,248,0.12),
                inset 0 1px 0 rgba(255,255,255,0.04) !important;
    outline: none !important;
}
.stTextInput input::placeholder, .stTextArea textarea::placeholder { color: #484F58 !important; }
.stTextInput label, .stTextArea label,
.stNumberInput label, .stSelectbox label {
    color: #6E7681 !important; font-size: 0.72rem !important; font-weight: 700 !important;
    letter-spacing: 0.07em !important; text-transform: uppercase !important; margin-bottom: 5px !important;
}

/* ── NUMBER INPUT ── */
[data-testid="stNumberInputContainer"] {
    border-radius: 8px !important;
    border: 1px solid rgba(255,255,255,0.08) !important;
    background: rgba(13,17,23,0.72) !important;
    backdrop-filter: blur(12px) !important;
    overflow: hidden !important;
}
[data-testid="stNumberInputContainer"]:focus-within {
    border-color: rgba(68,147,248,0.55) !important;
    box-shadow: 0 0 0 3px rgba(68,147,248,0.12) !important;
}
[data-testid="stNumberInputContainer"] input {
    border: none !important; box-shadow: none !important;
    background: transparent !important; color: #F0F6FC !important;
}
[data-testid="stNumberInputContainer"] button {
    background: rgba(22,27,34,0.8) !important;
    border-left: 1px solid rgba(255,255,255,0.06) !important; color: #8B949E !important;
}
[data-testid="stNumberInputContainer"] button:hover { background: rgba(33,38,45,0.9) !important; color: #F0F6FC !important; }

/* ── SELECT ── */
[data-baseweb="select"] > div {
    background: rgba(13,17,23,0.72) !important;
    backdrop-filter: blur(12px) !important;
    -webkit-backdrop-filter: blur(12px) !important;
    border: 1px solid rgba(255,255,255,0.08) !important;
    border-radius: 8px !important; color: #F0F6FC !important;
}
[data-baseweb="select"] > div:focus-within {
    border-color: rgba(68,147,248,0.55) !important;
    box-shadow: 0 0 0 3px rgba(68,147,248,0.12) !important;
}
[data-baseweb="menu"] {
    background: rgba(22,27,34,0.92) !important;
    backdrop-filter: blur(28px) !important;
    -webkit-backdrop-filter: blur(28px) !important;
    border: 1px solid rgba(255,255,255,0.08) !important;
    border-radius: 8px !important;
    box-shadow: 0 16px 48px rgba(0,0,0,0.6) !important;
}
[data-baseweb="option"] { background: transparent !important; color: #C9D1D9 !important; padding: 9px 14px !important; }
[data-baseweb="option"]:hover { background: rgba(255,255,255,0.05) !important; color: #F0F6FC !important; }

/* ── RADIO ── */
.stRadio [data-baseweb="radio"] label { color: #8B949E !important; font-size: 0.855rem !important; }
.stRadio [data-baseweb="radio"] label:hover { color: #C9D1D9 !important; }

/* ── TABS ── */
.stTabs [data-baseweb="tab-list"] {
    background: rgba(22,27,34,0.60) !important;
    backdrop-filter: blur(20px) !important;
    -webkit-backdrop-filter: blur(20px) !important;
    border-radius: 10px !important;
    padding: 4px !important; gap: 2px !important;
    border: 1px solid rgba(255,255,255,0.07) !important; border-bottom: none !important;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 7px !important; padding: 8px 18px !important;
    font-size: 0.855rem !important; font-weight: 500 !important;
    color: #8B949E !important; border: none !important; background: transparent !important;
    transition: color 0.12s !important;
}
.stTabs [data-baseweb="tab"]:hover { color: #C9D1D9 !important; }
.stTabs [aria-selected="true"] {
    background: rgba(33,38,45,0.85) !important;
    backdrop-filter: blur(10px) !important;
    color: #F0F6FC !important; font-weight: 700 !important;
    box-shadow: 0 1px 4px rgba(0,0,0,0.4),
                inset 0 1px 0 rgba(255,255,255,0.06) !important;
    border: 1px solid rgba(255,255,255,0.08) !important;
}
.stTabs [data-baseweb="tab-panel"] { padding-top: 18px !important; }

/* ── EXPANDERS ── */
[data-testid="stExpander"] {
    background: rgba(22,27,34,0.55) !important;
    backdrop-filter: blur(20px) !important;
    -webkit-backdrop-filter: blur(20px) !important;
    border: 1px solid rgba(255,255,255,0.07) !important;
    border-radius: 12px !important; overflow: hidden !important; margin-bottom: 0 !important;
}
[data-testid="stExpander"] summary {
    padding: 13px 18px !important; font-weight: 600 !important;
    font-size: 0.855rem !important; color: #8B949E !important;
    transition: color 0.12s, background 0.12s !important;
}
[data-testid="stExpander"] summary:hover { background: rgba(255,255,255,0.03) !important; color: #C9D1D9 !important; }
[data-testid="stExpander"] > div > div { background: transparent !important; padding: 0 18px 16px !important; }

/* ── DATAFRAME ── */
[data-testid="stDataFrame"] {
    border: 1px solid rgba(255,255,255,0.07) !important;
    border-radius: 12px !important; overflow: hidden !important;
    background: rgba(22,27,34,0.55) !important;
    backdrop-filter: blur(16px) !important;
    -webkit-backdrop-filter: blur(16px) !important;
}
[data-testid="stDataFrame"] * { color: #C9D1D9 !important; background: transparent !important; }

/* ── ALERTS / CAPTIONS / DIVIDERS ── */
[data-testid="stAlert"] { border-radius: 10px !important; font-size: 0.855rem !important; }
hr { border: none !important; border-top: 1px solid rgba(255,255,255,0.06) !important; margin: 18px 0 !important; }
[data-testid="stCaptionContainer"] p { color: #484F58 !important; font-size: 0.75rem !important; }
[data-testid="stSpinner"] p { color: #8B949E !important; }

/* ── SCROLLBAR ── */
::-webkit-scrollbar { width: 4px; height: 4px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.10); border-radius: 4px; }
::-webkit-scrollbar-thumb:hover { background: #4493F8; }
</style>
""", unsafe_allow_html=True)

# ── Permanent background orbs ─────────────────────────────────────────────────
st.markdown("""
<div class="bg-orb" style="width:800px;height:800px;top:-300px;left:-260px;
    background:radial-gradient(circle,rgba(28,110,243,0.38),transparent 65%);
    animation:orbFloat 16s ease-in-out infinite;"></div>
<div class="bg-orb" style="width:600px;height:600px;top:28%;right:-180px;
    background:radial-gradient(circle,rgba(124,58,237,0.32),transparent 65%);
    animation:orbFloat 12s ease-in-out infinite;animation-delay:-4s;"></div>
<div class="bg-orb" style="width:700px;height:700px;bottom:-260px;left:18%;
    background:radial-gradient(circle,rgba(13,148,136,0.28),transparent 65%);
    animation:orbFloat 18s ease-in-out infinite;animation-delay:-9s;"></div>
<div class="bg-orb" style="width:420px;height:420px;bottom:12%;right:6%;
    background:radial-gradient(circle,rgba(236,72,153,0.22),transparent 65%);
    animation:orbFloat 13s ease-in-out infinite;animation-delay:-6s;"></div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
#  CITY DATA
# ─────────────────────────────────────────────────────────────────────────────
CITY_COORDS = {
    "City Center":         (26.7280, 88.4000),
    "Railway Station":     (26.7200, 88.4200),
    "Shopping Mall":       (26.7320, 88.4100),
    "IT Park":             (26.7000, 88.4300),
    "Airport":             (26.6800, 88.3300),
    "University":          (26.7200, 88.3900),
    "Bus Terminal":        (26.7400, 88.3800),
    "Hospital":            (26.7260, 88.4020),
    "Police Headquarters": (26.7240, 88.4060),
    "Market Square":       (26.7300, 88.3980),
}
ROADS = {
    ("City Center","Railway Station"):4.0,("City Center","Shopping Mall"):3.0,
    ("City Center","IT Park"):6.0,("City Center","Hospital"):2.0,
    ("City Center","Market Square"):1.5,("Railway Station","Bus Terminal"):2.0,
    ("Railway Station","Shopping Mall"):3.0,("Railway Station","Market Square"):2.5,
    ("Railway Station","Police Headquarters"):3.0,("Shopping Mall","University"):4.0,
    ("Shopping Mall","Hospital"):3.0,("IT Park","University"):5.0,
    ("IT Park","Airport"):8.0,("Bus Terminal","University"):6.0,
    ("Bus Terminal","Market Square"):3.0,("Bus Terminal","Airport"):9.0,
    ("University","Airport"):7.0,("University","Hospital"):4.0,
    ("Hospital","Police Headquarters"):1.5,("Market Square","Police Headquarters"):2.0,
}
_SEED_ZONES = [
    {"name":"Dark Alley","lat":26.725,"lon":88.405,"radius_m":120,"reason":"Poor lighting","ts":"2024-01-01"},
    {"name":"Old Overpass","lat":26.718,"lon":88.415,"radius_m":180,"reason":"Muggings reported","ts":"2024-01-01"},
]
_SEED_REPORTS = [
    {
        "id": "r001", "place_name": "Night Market Lane",
        "lat": 26.7195, "lon": 88.4175,
        "description": "Very dark stretch behind the night market. No street lights and minimal foot traffic after 9 PM.",
        "reporter": "Priya S.", "timestamp": "2024-03-15T21:30:00",
        "unsafe_votes": 7, "safe_votes": 1,
        "threads": [
            {"user":"Rahul M.","text":"Snatching incident happened here last month near the tea stall.","vote":"unsafe","timestamp":"2024-03-16T10:00:00"},
            {"user":"Anjali K.","text":"I stopped using this route after 8 PM. Feels very isolated.","vote":"unsafe","timestamp":"2024-03-17T09:15:00"},
            {"user":"Deepak R.","text":"Saw two suspicious people loitering here on Tuesday night.","vote":"unsafe","timestamp":"2024-03-18T22:00:00"},
            {"user":"Local Shop","text":"Police did increase patrol last week, getting slightly better.","vote":"safe","timestamp":"2024-03-19T11:30:00"},
        ],
    },
    {
        "id": "r002", "place_name": "Railway Station Underpass",
        "lat": 26.7205, "lon": 88.4195,
        "description": "Underpass connecting the two platforms. Poor lighting late at night, deserted after 11 PM.",
        "reporter": "Meera T.", "timestamp": "2024-03-10T20:15:00",
        "unsafe_votes": 3, "safe_votes": 4,
        "threads": [
            {"user":"Suresh B.","text":"CCTV was installed last month. Feels considerably safer now.","vote":"safe","timestamp":"2024-03-11T08:00:00"},
            {"user":"Kavita R.","text":"CCTV is there but I still feel nervous after midnight.","vote":"unsafe","timestamp":"2024-03-12T19:45:00"},
            {"user":"Station Staff","text":"Security personnel present 24/7 at both ends of the underpass.","vote":"safe","timestamp":"2024-03-13T07:00:00"},
            {"user":"Nitin P.","text":"Took this at 10 PM, felt fine. Lights are working well now.","vote":"safe","timestamp":"2024-03-14T22:30:00"},
        ],
    },
    {
        "id": "r003", "place_name": "IT Park Back Road",
        "lat": 26.7010, "lon": 88.4280,
        "description": "Isolated single-lane road behind IT Park campus. Originally had no lights or foot traffic.",
        "reporter": "Dev P.", "timestamp": "2024-04-01T22:00:00",
        "unsafe_votes": 2, "safe_votes": 6,
        "threads": [
            {"user":"IT Worker 1","text":"New LED streetlights were installed in March. Much brighter now.","vote":"safe","timestamp":"2024-04-02T09:00:00"},
            {"user":"Pooja N.","text":"Confirmed — lights working, security guard at gate till 10 PM.","vote":"safe","timestamp":"2024-04-03T10:00:00"},
            {"user":"Ravi K.","text":"Used this shortcut yesterday evening, felt completely fine.","vote":"safe","timestamp":"2024-04-04T18:00:00"},
            {"user":"Freelancer","text":"Still dark past the last lamp post. Avoid the far end.","vote":"unsafe","timestamp":"2024-04-05T21:00:00"},
        ],
    },
]

# ─────────────────────────────────────────────────────────────────────────────
#  SESSION STATE
# ─────────────────────────────────────────────────────────────────────────────
_defaults = {
    "unsafe_zones":      _SEED_ZONES.copy(),
    "comments":          [],
    "voice_enabled":     True,
    "nav_result":        None,
    "nav_start":         None,
    "nav_end":           None,
    "user_location":     None,
    "search_from":       None,
    "search_to":         None,
    "community_reports": [dict(r) for r in _SEED_REPORTS],
    "rep_geocoded":      None,
}
for k, v in _defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ─────────────────────────────────────────────────────────────────────────────
#  PIPELINE — geocoding, routing, helpers
# ─────────────────────────────────────────────────────────────────────────────

@st.cache_data(ttl=3600, show_spinner=False)
def geocode(query: str) -> dict | None:
    try:
        g = Nominatim(user_agent="smarttravel-epravas-kvbagdogra", timeout=10)
        loc = g.geocode(query, language="en")
        if loc:
            return {"lat": loc.latitude, "lon": loc.longitude, "address": loc.address}
    except Exception:
        pass
    return None

@st.cache_data(ttl=300, show_spinner=False)
def osrm_route(s_lat, s_lon, e_lat, e_lon) -> dict | None:
    url = (f"http://router.project-osrm.org/route/v1/driving/"
           f"{s_lon},{s_lat};{e_lon},{e_lat}?overview=full&geometries=geojson&steps=true")
    try:
        r = requests.get(url, timeout=12).json()
        if r.get("code") == "Ok" and r.get("routes"):
            rt = r["routes"][0]
            return {
                "coords":     [[c[1], c[0]] for c in rt["geometry"]["coordinates"]],
                "distance_m": rt["distance"],
                "duration_s": rt["duration"],
                "steps":      rt["legs"][0]["steps"] if rt.get("legs") else [],
            }
    except Exception:
        pass
    return None

def step_instruction(step: dict) -> tuple:
    m, t = step.get("maneuver", {}), ""
    t   = m.get("type", "")
    mod = m.get("modifier", "")
    name = step.get("name", "") or "the road"
    dist = step.get("distance", 0.0)
    arrows = {"left":"← Turn left","right":"→ Turn right","slight left":"↖ Bear left",
              "slight right":"↗ Bear right","sharp left":"↩ Sharp left",
              "sharp right":"↪ Sharp right","straight":"↑ Go straight","uturn":"↩ U-turn"}
    if t == "depart":       text = f"↑ Head {mod} on {name}"
    elif t == "arrive":     text = "📍 You have arrived"
    elif t == "turn":       text = f"{arrows.get(mod,'→ Turn')} onto {name}"
    elif t in ("new name","continue"): text = f"↑ Continue on {name}"
    elif t == "merge":      text = f"⤵ Merge onto {name}"
    elif t in ("on ramp","ramp"): text = f"⤵ Take the ramp onto {name}"
    elif t == "off ramp":   text = f"⤴ Take exit onto {name}"
    elif t in ("roundabout","rotary"): text = f"⊙ Roundabout — exit onto {name}"
    else:                   text = f"↑ Continue onto {name}"
    return text, dist

def fmt_dist(m: float) -> str:
    return f"{m/1000:.1f} km" if m >= 1000 else f"{int(m)} m"

@st.cache_data(ttl=60)
def traffic_now() -> tuple:
    h = datetime.datetime.now().hour
    if 8 <= h <= 11 or 17 <= h <= 20: return 0.9, "High",   "#F85149"
    if 7 <= h < 8  or 11 < h <= 16:  return 0.5, "Medium", "#E3B341"
    return 0.2, "Low", "#3FB950"

def interpolate(start, end, steps=20):
    s_lat, s_lon = start; e_lat, e_lon = end
    return [(s_lat+(e_lat-s_lat)*i/steps, s_lon+(e_lon-s_lon)*i/steps)
            for i in range(steps+1)]

def segment_scores(coords, window=3):
    n = len(coords)
    return [compute_safety_score(coords[max(0,i-window):min(n,i+window+1)])
            for i in range(n-1)]

def validate_coords(lat, lon):
    if not (-90 <= lat <= 90):   return False, "Latitude must be −90 to 90."
    if not (-180 <= lon <= 180): return False, "Longitude must be −180 to 180."
    return True, ""

def report_color_info(rep: dict) -> tuple:
    """Return (color, label, unsafe_ratio) based on community votes."""
    th = rep.get("threads", [])
    u  = rep.get("unsafe_votes", 0) + sum(1 for t in th if t["vote"] == "unsafe")
    s  = rep.get("safe_votes",   0) + sum(1 for t in th if t["vote"] == "safe")
    total = u + s
    if total == 0:
        return "#E3B341", "Reported", 0.5
    r = u / total
    if r > 0.65:  return "#F85149", "High Risk",       r
    if r >= 0.35: return "#F0883E", "Moderate Risk",   r
    return         "#E3B341", "Community Safe",        r

def avatar_color(name: str) -> str:
    palette = ["#388BFD","#3FB950","#E3B341","#F0883E","#BC8CFF","#F85149","#58A6FF"]
    return palette[sum(ord(c) for c in name) % len(palette)]

def speak(text: str):
    if not st.session_state.get("voice_enabled"): return
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as f: tmp = f.name
        gTTS(text=text, lang="en").save(tmp)
        with open(tmp, "rb") as f: b64 = base64.b64encode(f.read()).decode()
        os.unlink(tmp)
        st.markdown(f'<audio autoplay controls style="width:100%;margin-top:10px;'
                    f'border-radius:8px;accent-color:#4493F8;">'
                    f'<source src="data:audio/mp3;base64,{b64}" type="audio/mp3"></audio>',
                    unsafe_allow_html=True)
    except Exception: pass

# ─────────────────────────────────────────────────────────────────────────────
#  MAP BUILDER
# ─────────────────────────────────────────────────────────────────────────────
SATELLITE_TILES = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
SATELLITE_ATTR  = "Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye"

def base_map(lat: float, lon: float, zoom: int = 13) -> folium.Map:
    m = folium.Map(location=[lat, lon], zoom_start=zoom, tiles=None)
    folium.TileLayer("CartoDB Voyager",    name="Map",       overlay=False, control=True, show=True).add_to(m)
    folium.TileLayer(SATELLITE_TILES, attr=SATELLITE_ATTR,
                     name="Satellite", overlay=False, control=True, show=False).add_to(m)
    folium.TileLayer("CartoDB dark_matter", name="Dark",     overlay=False, control=True, show=False).add_to(m)
    folium.LayerControl(position="topright", collapsed=False).add_to(m)
    plugins.LocateControl(auto_start=False, position="bottomright",
                          strings={"title":"Show my location"}).add_to(m)
    return m

# ─────────────────────────────────────────────────────────────────────────────
#  UI PRIMITIVES
# ─────────────────────────────────────────────────────────────────────────────

def page_header(title: str, subtitle: str = ""):
    season = get_season_label()
    sub = (f'<p style="margin:6px 0 0;color:#6E7681;font-size:0.875rem;font-weight:400;">'
           f'{subtitle}</p>') if subtitle else ""
    st.markdown(f"""
    <div style="padding-bottom:20px;margin-bottom:28px;
                border-bottom:1px solid #21262D;position:relative;">
        <div style="position:absolute;bottom:-1px;left:0;width:48px;height:2px;
                    background:linear-gradient(90deg,#4493F8,transparent);border-radius:2px;"></div>
        <div style="display:flex;justify-content:space-between;align-items:flex-start;">
            <div>
                <h1 style="margin:0;font-size:1.6rem;font-weight:900;color:#F0F6FC;
                           letter-spacing:-0.03em;line-height:1.2;">{title}</h1>
                {sub}
            </div>
            <span style="background:rgba(22,27,34,0.65);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);
                         border:1px solid rgba(255,255,255,0.08);border-radius:20px;
                         padding:5px 12px;font-size:0.73rem;color:#6E7681;font-weight:500;
                         white-space:nowrap;margin-left:16px;flex-shrink:0;
                         box-shadow:0 2px 8px rgba(0,0,0,0.4);">{season}</span>
        </div>
    </div>""", unsafe_allow_html=True)


def section_label(text: str, mt: int = 24):
    st.markdown(
        f'<p style="font-size:0.68rem;font-weight:800;color:#484F58;letter-spacing:0.12em;'
        f'text-transform:uppercase;margin:{mt}px 0 10px;line-height:1;">{text}</p>',
        unsafe_allow_html=True)


def info_card(msg: str, kind: str = "info"):
    cfg = {
        "info":    ("rgba(12,26,46,0.72)",  "#4493F8", "rgba(68,147,248,0.18)",  "ℹ"),
        "success": ("rgba(10,26,13,0.72)",  "#3FB950", "rgba(63,185,80,0.18)",   "✓"),
        "warning": ("rgba(28,20,0,0.72)",   "#E3B341", "rgba(227,179,65,0.18)",  "⚠"),
        "danger":  ("rgba(28,9,8,0.72)",    "#F85149", "rgba(248,81,73,0.18)",   "✕"),
    }
    bg, fg, bdr, ico = cfg.get(kind, cfg["info"])
    st.markdown(f"""
    <div style="background:{bg};backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);
                border:1px solid {bdr};border-radius:9px;
                padding:10px 14px;font-size:0.855rem;color:{fg};line-height:1.5;
                display:flex;align-items:flex-start;gap:10px;margin:6px 0;">
        <span style="font-weight:800;flex-shrink:0;margin-top:1px;">{ico}</span>
        <span>{msg}</span>
    </div>""", unsafe_allow_html=True)


def empty_state(icon: str, title: str, desc: str):
    st.markdown(f"""
    <div style="text-align:center;padding:56px 24px;
                background:rgba(22,27,34,0.50);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);
                border:1px dashed rgba(255,255,255,0.08);border-radius:14px;margin:8px 0;">
        <div style="font-size:2.5rem;margin-bottom:14px;filter:grayscale(0.3);">{icon}</div>
        <p style="margin:0 0 6px;font-size:0.9375rem;font-weight:700;color:#C9D1D9;">{title}</p>
        <p style="margin:0;font-size:0.84rem;color:#6E7681;max-width:280px;
                  margin-left:auto;margin-right:auto;line-height:1.6;">{desc}</p>
    </div>""", unsafe_allow_html=True)


def map_wrap_open():
    st.markdown('<div style="border-radius:14px;overflow:hidden;'
                'border:1px solid rgba(255,255,255,0.08);'
                'box-shadow:0 16px 48px rgba(0,0,0,0.6);">', unsafe_allow_html=True)

def map_wrap_close():
    st.markdown("</div>", unsafe_allow_html=True)

def card(padding="22px 24px"):
    return (f'background:rgba(22,27,34,0.60);'
            f'backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);'
            f'border:1px solid rgba(255,255,255,0.07);border-radius:14px;padding:{padding};'
            f'box-shadow:0 8px 32px rgba(0,0,0,0.4),inset 0 1px 0 rgba(255,255,255,0.04);')

def vote_bar_html(unsafe: int, safe: int, color: str) -> str:
    total = unsafe + safe
    pct   = int(unsafe / total * 100) if total else 50
    u_col, s_col = color, "#3FB950"
    return f"""
    <div style="margin:12px 0 10px;">
        <div style="display:flex;justify-content:space-between;align-items:center;
                    margin-bottom:6px;">
            <span style="font-size:0.72rem;font-weight:700;color:{u_col};">
                ⚠ {unsafe} unsafe
            </span>
            <span style="font-size:0.68rem;color:#484F58;font-weight:600;">{pct}%</span>
            <span style="font-size:0.72rem;font-weight:700;color:{s_col};">
                {safe} safe ✓
            </span>
        </div>
        <div style="background:rgba(33,38,45,0.70);border-radius:3px;height:4px;overflow:hidden;">
            <div style="width:{pct}%;height:100%;background:{color};border-radius:3px;"></div>
        </div>
    </div>"""

def risk_badge(label: str, color: str) -> str:
    return (f'<span style="font-size:0.62rem;font-weight:800;color:{color};'
            f'background:{color}1A;border:1px solid {color}40;padding:2px 9px;'
            f'border-radius:20px;letter-spacing:0.08em;text-transform:uppercase;">'
            f'{label}</span>')

# ─────────────────────────────────────────────────────────────────────────────
#  SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────
st.sidebar.markdown("""
<div style="padding:4px 4px 16px;">
    <div style="display:flex;align-items:center;gap:10px;margin-bottom:4px;">
        <div style="width:32px;height:32px;background:linear-gradient(135deg,#1c6ef3,#0d47a1);
                    border-radius:8px;display:flex;align-items:center;justify-content:center;
                    font-size:1rem;flex-shrink:0;">🗺️</div>
        <div>
            <div style="font-size:0.97rem;font-weight:800;color:#F0F6FC;
                        letter-spacing:-0.02em;line-height:1.1;">SmartTravel</div>
            <div style="font-size:0.62rem;color:#484F58;letter-spacing:0.1em;
                        text-transform:uppercase;font-weight:600;">E-Pravas</div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)
st.sidebar.markdown("---")
st.sidebar.toggle("Voice Guidance", key="voice_enabled")
st.sidebar.markdown("---")

_tl, _tlabel, _tc = traffic_now()
st.sidebar.metric("Live Traffic",      _tlabel)
st.sidebar.metric("Unsafe Zones",      len(st.session_state["unsafe_zones"]))
st.sidebar.metric("Community Reports", len(st.session_state["community_reports"]))
st.sidebar.markdown("---")
st.sidebar.caption("PM SHRI KV AFS Bagdogra")

# ─────────────────────────────────────────────────────────────────────────────
#  TOP NAVIGATION BAR
# ─────────────────────────────────────────────────────────────────────────────
mode = option_menu(
    menu_title=None,
    options=["Navigation", "City Map", "Safety Mode", "Community Safety", "Dashboard"],
    icons=["compass", "map", "shield-shaded", "people-fill", "bar-chart-fill"],
    orientation="horizontal",
    default_index=0,
    styles={
        "container": {
            "padding": "5px",
            "background-color": "#161B22",
            "border": "1px solid #30363D",
            "border-radius": "12px",
            "margin-bottom": "16px",
        },
        "icon": {"color": "#8B949E", "font-size": "15px"},
        "nav-link": {
            "font-size": "0.875rem",
            "font-weight": "600",
            "color": "#8B949E",
            "border-radius": "8px",
            "padding": "9px 18px",
            "--hover-color": "rgba(255,255,255,0.05)",
        },
        "nav-link-selected": {
            "background-color": "#21262D",
            "color": "#F0F6FC",
            "font-weight": "700",
        },
    },
)

# ─────────────────────────────────────────────────────────────────────────────
#  PAGE — NAVIGATION
# ─────────────────────────────────────────────────────────────────────────────
if mode == "Navigation":
    page_header("Navigation", "Search any destination — get real driving directions.")

    panel, mapview = st.columns([4, 6], gap="large")

    with panel:
        # FROM
        section_label("Starting Point", mt=0)
        from_mode = st.radio("from_mode",
            ["My Current Location", "Search a place", "Enter coordinates"],
            horizontal=True, label_visibility="collapsed", key="from_mode_r")

        start_lat = start_lon = None
        start_label = ""

        if from_mode == "My Current Location":
            if HAS_GEO:
                if st.button("📍 Detect My Location", use_container_width=True):
                    st.session_state["user_location"] = None
                    st.rerun()
                if st.session_state.get("user_location") is None:
                    with st.spinner("Requesting GPS…"):
                        try:
                            geo = get_geolocation()
                            if geo and geo.get("coords"):
                                st.session_state["user_location"] = (
                                    geo["coords"]["latitude"], geo["coords"]["longitude"])
                        except Exception: pass
                if st.session_state.get("user_location"):
                    ul = st.session_state["user_location"]
                    start_lat, start_lon = ul
                    start_label = f"My Location ({start_lat:.4f}, {start_lon:.4f})"
                    info_card(f"Location detected: <b>{start_lat:.5f}, {start_lon:.5f}</b>", "success")
                else:
                    info_card("Click above to detect your location. Your browser will ask for permission.", "info")
            else:
                info_card("Geolocation unavailable — use Search or Enter coordinates.", "warning")

        elif from_mode == "Search a place":
            from_q = st.text_input("", placeholder="e.g. Siliguri Junction, West Bengal",
                                   key="from_search", label_visibility="collapsed")
            if from_q:
                with st.spinner("Searching…"):
                    res = geocode(from_q)
                if res:
                    start_lat, start_lon = res["lat"], res["lon"]
                    start_label = res["address"][:60] + "…" if len(res["address"]) > 60 else res["address"]
                    st.session_state["search_from"] = (start_lat, start_lon, start_label)
                    info_card(start_label, "success")
                else:
                    st.session_state["search_from"] = None
                    info_card("Location not found. Try a more specific name.", "warning")
        else:
            cc1, cc2 = st.columns(2)
            with cc1: start_lat = st.number_input("Latitude",  value=26.7280, format="%.6f", key="s_lat", step=0.001)
            with cc2: start_lon = st.number_input("Longitude", value=88.4000, format="%.6f", key="s_lon", step=0.001)
            start_label = f"{start_lat:.5f}, {start_lon:.5f}"

        # TO
        section_label("Destination")
        to_mode = st.radio("to_mode", ["Search a place", "Enter coordinates"],
                           horizontal=True, label_visibility="collapsed", key="to_mode_r")
        end_lat = end_lon = None
        end_label = ""

        if to_mode == "Search a place":
            to_q = st.text_input("", placeholder="e.g. Bagdogra Airport, West Bengal",
                                 key="to_search", label_visibility="collapsed")
            if to_q:
                with st.spinner("Searching…"):
                    res = geocode(to_q)
                if res:
                    end_lat, end_lon = res["lat"], res["lon"]
                    end_label = res["address"][:60] + "…" if len(res["address"]) > 60 else res["address"]
                    st.session_state["search_to"] = (end_lat, end_lon, end_label)
                    info_card(end_label, "success")
                else:
                    st.session_state["search_to"] = None
                    info_card("Destination not found. Try a more specific name.", "warning")
        else:
            dc1, dc2 = st.columns(2)
            with dc1: end_lat = st.number_input("Latitude",  value=26.6800, format="%.6f", key="e_lat", step=0.001)
            with dc2: end_lon = st.number_input("Longitude", value=88.3300, format="%.6f", key="e_lon", step=0.001)
            end_label = f"{end_lat:.5f}, {end_lon:.5f}"

        st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)

        if st.button("Get Directions", type="primary", use_container_width=True):
            if start_lat is None or end_lat is None:
                info_card("Set both a starting point and destination first.", "warning")
            else:
                ok1, m1 = validate_coords(start_lat, start_lon)
                ok2, m2 = validate_coords(end_lat,   end_lon)
                if not ok1: info_card(f"Start: {m1}", "danger")
                elif not ok2: info_card(f"End: {m2}", "danger")
                else:
                    with st.spinner("Fetching real-time route…"):
                        route = osrm_route(start_lat, start_lon, end_lat, end_lon)
                    if route:
                        st.session_state.update(nav_result=route,
                            nav_start=(start_lat, start_lon, start_label),
                            nav_end=(end_lat, end_lon, end_label))
                    else:
                        info_card("Could not fetch route. Check your connection.", "danger")

        # Route summary
        nr = st.session_state.get("nav_result")
        if nr:
            ns = st.session_state["nav_start"]
            ne = st.session_state["nav_end"]
            t_level, t_label, t_color = traffic_now()
            dist_km  = nr["distance_m"] / 1000
            dur_base = int(nr["duration_s"] / 60)
            dur_adj  = int(dur_base * {"High":1.6,"Medium":1.25,"Low":1.0}.get(t_label,1.0))

            st.markdown(f"""
            <div style="{card('0')}margin:16px 0 12px;overflow:hidden;">
                <div style="display:grid;grid-template-columns:repeat(3,1fr);
                            border-bottom:1px solid #21262D;">
                    <div style="padding:18px 16px;text-align:center;border-right:1px solid #21262D;">
                        <div style="font-size:0.62rem;font-weight:800;color:#484F58;
                                    text-transform:uppercase;letter-spacing:0.1em;
                                    margin-bottom:6px;">Distance</div>
                        <div style="font-size:1.5rem;font-weight:900;color:#F0F6FC;
                                    letter-spacing:-0.02em;">{dist_km:.1f}<span style="font-size:0.8rem;color:#6E7681;font-weight:500;margin-left:3px;">km</span></div>
                    </div>
                    <div style="padding:18px 16px;text-align:center;border-right:1px solid #21262D;">
                        <div style="font-size:0.62rem;font-weight:800;color:#484F58;
                                    text-transform:uppercase;letter-spacing:0.1em;
                                    margin-bottom:6px;">ETA</div>
                        <div style="font-size:1.5rem;font-weight:900;color:#F0F6FC;
                                    letter-spacing:-0.02em;">~{dur_adj}<span style="font-size:0.8rem;color:#6E7681;font-weight:500;margin-left:3px;">min</span></div>
                    </div>
                    <div style="padding:18px 16px;text-align:center;">
                        <div style="font-size:0.62rem;font-weight:800;color:#484F58;
                                    text-transform:uppercase;letter-spacing:0.1em;
                                    margin-bottom:6px;">Traffic</div>
                        <div style="font-size:1.5rem;font-weight:900;color:{t_color};
                                    letter-spacing:-0.02em;">{t_label}</div>
                    </div>
                </div>
                <div style="padding:12px 16px;display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
                    <div style="display:flex;align-items:center;gap:6px;min-width:0;">
                        <span style="width:7px;height:7px;background:#3FB950;border-radius:50%;flex-shrink:0;"></span>
                        <span style="font-size:0.78rem;color:#8B949E;overflow:hidden;
                                     text-overflow:ellipsis;white-space:nowrap;">{ns[2][:38]}</span>
                    </div>
                    <span style="color:#30363D;font-size:0.9rem;">›</span>
                    <div style="display:flex;align-items:center;gap:6px;min-width:0;">
                        <span style="width:7px;height:7px;background:#F85149;border-radius:50%;flex-shrink:0;"></span>
                        <span style="font-size:0.78rem;color:#8B949E;overflow:hidden;
                                     text-overflow:ellipsis;white-space:nowrap;">{ne[2][:38]}</span>
                    </div>
                </div>
            </div>""", unsafe_allow_html=True)

            # Turn-by-turn
            steps = nr.get("steps", [])
            if steps:
                with st.expander(f"Turn-by-Turn  ·  {len([s for s in steps if s.get('distance',0)>=1])} steps", expanded=True):
                    for i, step in enumerate(steps):
                        if step.get("distance", 0) < 1 and 0 < i < len(steps)-1:
                            continue
                        txt, dist = step_instruction(step)
                        is_arrive = "arrive" in txt.lower()
                        bg  = "#0A1A0D" if is_arrive else "transparent"
                        fg  = "#3FB950" if is_arrive else "#C9D1D9"
                        bdr = "rgba(63,185,80,0.2)" if is_arrive else "#21262D"
                        st.markdown(f"""
                        <div style="display:flex;justify-content:space-between;align-items:center;
                                    padding:9px 0;border-bottom:1px solid {bdr};background:{bg};
                                    border-radius:4px;padding-left:{('6px' if is_arrive else '0')};">
                            <div style="display:flex;align-items:center;gap:10px;">
                                <span style="background:rgba(33,38,45,0.80);backdrop-filter:blur(8px);
                                             color:#6E7681;border-radius:50%;
                                             width:22px;height:22px;display:flex;align-items:center;
                                             justify-content:center;font-size:0.65rem;font-weight:800;
                                             flex-shrink:0;">{i+1}</span>
                                <span style="font-size:0.855rem;color:{fg};">{txt}</span>
                            </div>
                            <span style="font-size:0.75rem;color:#484F58;font-weight:600;
                                         white-space:nowrap;margin-left:8px;">{fmt_dist(dist)}</span>
                        </div>""", unsafe_allow_html=True)

            speak(f"Route found. {dist_km:.1f} kilometres, approximately {dur_adj} minutes. Traffic is {t_label}.")

            if st.button("✕  Clear Route"):
                st.session_state.update(nav_result=None, nav_start=None, nav_end=None)
                st.rerun()

    with mapview:
        nr = st.session_state.get("nav_result")
        ns = st.session_state.get("nav_start")
        ne = st.session_state.get("nav_end")
        sf = st.session_state.get("search_from")
        se = st.session_state.get("search_to")

        if nr and ns and ne:
            center = [(ns[0]+ne[0])/2, (ns[1]+ne[1])/2]; zoom = 12
        elif se:
            center = [se[0], se[1]]; zoom = 14
        elif sf:
            center = [sf[0], sf[1]]; zoom = 14
        elif st.session_state.get("user_location"):
            ul = st.session_state["user_location"]; center = [ul[0], ul[1]]; zoom = 14
        else:
            center = [26.7280, 88.4000]; zoom = 12

        m = base_map(center[0], center[1], zoom)

        if nr and ns and ne:
            folium.PolyLine(nr["coords"], color="#4493F8", weight=6, opacity=0.9, smooth_factor=1).add_to(m)
            folium.CircleMarker([ns[0],ns[1]], radius=10, color="#0D1117", weight=2,
                fill=True, fill_color="#3FB950", fill_opacity=1, tooltip=f"Start: {ns[2]}").add_to(m)
            folium.Marker([ns[0],ns[1]], tooltip=f"Start: {ns[2]}", icon=folium.Icon(color="green", icon="home")).add_to(m)
            folium.Marker([ne[0],ne[1]], tooltip=f"Destination: {ne[2]}", icon=folium.Icon(color="red", icon="flag")).add_to(m)
        else:
            if sf:
                folium.Marker([sf[0],sf[1]], tooltip=f"From: {sf[2]}", icon=folium.Icon(color="green", icon="home")).add_to(m)
                folium.CircleMarker([sf[0],sf[1]], radius=10, color="#0D1117", weight=2,
                    fill=True, fill_color="#3FB950", fill_opacity=0.9).add_to(m)
            if se:
                folium.Marker([se[0],se[1]], tooltip=f"To: {se[2]}", icon=folium.Icon(color="red", icon="flag")).add_to(m)
                folium.CircleMarker([se[0],se[1]], radius=10, color="#0D1117", weight=2,
                    fill=True, fill_color="#F85149", fill_opacity=0.9).add_to(m)
            if sf and se:
                folium.PolyLine([[sf[0],sf[1]],[se[0],se[1]]], color="#4493F8", weight=2,
                    opacity=0.35, dash_array="6 6", tooltip="Click 'Get Directions' for the real route").add_to(m)

        if st.session_state.get("user_location") and not nr:
            ul = st.session_state["user_location"]
            folium.CircleMarker([ul[0],ul[1]], radius=10, color="#4493F8", weight=2,
                fill=True, fill_color="#4493F8", fill_opacity=0.8, tooltip="Your location").add_to(m)

        map_wrap_open()
        st_folium(m, height=680, width=None, key="nav_map")
        map_wrap_close()
        st.caption("Map  ·  Satellite  ·  Dark  —  layer switcher top-right  ·  locate me bottom-right")


# ─────────────────────────────────────────────────────────────────────────────
#  PAGE — CITY MAP
# ─────────────────────────────────────────────────────────────────────────────
elif mode == "City Map":
    page_header("City Map", "Interactive city overview with route planning.")

    tab_map, tab_places, tab_report = st.tabs(["Map & Routes", "Add Places", "Report Unsafe Zone"])

    with tab_map:
        ac1, ac2 = st.columns(2)
        with ac1: origin      = st.selectbox("Origin",      list(CITY_COORDS.keys()), key="cm_orig")
        with ac2: destination = st.selectbox("Destination", [p for p in CITY_COORDS if p != origin], key="cm_dest")

        oc = CITY_COORDS[origin]; dc = CITY_COORDS[destination]
        c_lat, c_lon = (oc[0]+dc[0])/2, (oc[1]+dc[1])/2

        def _dijkstra(start, end):
            g = {}
            for (u,v), d in ROADS.items():
                g.setdefault(u,{})[v]=d; g.setdefault(v,{})[u]=d
            dist = {n:math.inf for n in g}; prev = {n:None for n in g}
            dist[start]=0; pq=[(0,start)]; vis=set()
            while pq:
                d_u, u = heappop(pq)
                if u in vis: continue
                vis.add(u)
                if u == end: break
                for v, w in g.get(u,{}).items():
                    if d_u+w < dist[v]:
                        dist[v]=d_u+w; prev[v]=u; heappush(pq,(dist[v],v))
            if dist[end]==math.inf: return [], math.inf
            path, node = [], end
            while node: path.append(node); node=prev[node]
            return path[::-1], dist[end]

        path, dist_km = _dijkstra(origin, destination)
        m = base_map(c_lat, c_lon, zoom=13)

        if path and len(path) >= 2:
            folium.PolyLine([CITY_COORDS[p] for p in path if p in CITY_COORDS],
                color="#4493F8", weight=5, opacity=0.9,
                tooltip=f"Route: {dist_km:.1f} km").add_to(m)

        for place, (lat, lon) in CITY_COORDS.items():
            fill = "#3FB950" if place==origin else ("#F85149" if place==destination else ("#4493F8" if place in path else "#484F58"))
            folium.CircleMarker([lat,lon], radius=9 if place in (origin,destination) else 6,
                color="#0D1117", weight=2, fill=True, fill_color=fill,
                fill_opacity=0.95, tooltip=place).add_to(m)

        for z in st.session_state["unsafe_zones"]:
            folium.Circle([z["lat"],z["lon"]], radius=z.get("radius_m",150),
                color="#F85149", fill=True, fill_color="#F85149",
                fill_opacity=0.15, tooltip=f"Unsafe: {z['name']}").add_to(m)

        map_wrap_open()
        st_folium(m, height=540, width=None, key="city_map")
        map_wrap_close()

        if path:
            t_level, t_label, _ = traffic_now()
            speed = 15 if t_level>=0.8 else (25 if t_level>=0.4 else 40)
            eta_m = max(1, round((dist_km/speed)*60))
            st.markdown(f"""
            <div style="{card('13px 18px')}margin-top:12px;display:flex;gap:16px;align-items:center;flex-wrap:wrap;">
                <span style="font-size:0.62rem;font-weight:800;color:#484F58;
                             text-transform:uppercase;letter-spacing:0.1em;white-space:nowrap;">
                    Best Route
                </span>
                <span style="font-size:0.875rem;color:#8B949E;flex:1;min-width:0;">
                    {"  ›  ".join(f'<b style="color:#C9D1D9;">{p}</b>' for p in path)}
                </span>
                <span style="font-size:0.875rem;color:#F0F6FC;font-weight:700;white-space:nowrap;">
                    {dist_km:.1f} km · ~{eta_m} min
                </span>
            </div>""", unsafe_allow_html=True)

    with tab_places:
        section_label("Add a Custom Location", mt=0)
        st.markdown(f'<div style="{card()}">', unsafe_allow_html=True)
        pc1, pc2, pc3 = st.columns(3)
        with pc1: pname = st.text_input("Name",      placeholder="e.g. My School",  key="cp_name")
        with pc2: plat  = st.text_input("Latitude",  placeholder="26.7250",          key="cp_lat")
        with pc3: plon  = st.text_input("Longitude", placeholder="88.4050",          key="cp_lon")
        if st.button("Add to Map", type="primary"):
            if pname and plat and plon:
                try:
                    ok, msg = validate_coords(float(plat), float(plon))
                    if ok:   CITY_COORDS[pname]=(float(plat),float(plon)); info_card(f"<b>{pname}</b> added.", "success")
                    else:    info_card(msg, "danger")
                except ValueError: info_card("Invalid numbers.", "danger")
            else: info_card("Fill all three fields.", "warning")
        st.markdown("</div>", unsafe_allow_html=True)

    with tab_report:
        section_label("Submit a Safety Report", mt=0)
        st.markdown(f'<div style="{card()}">', unsafe_allow_html=True)
        all_p = list(CITY_COORDS.keys())
        rc1, rc2 = st.columns(2)
        with rc1:
            u_place  = st.selectbox("Location", ["— select —"]+all_p+["Custom coordinates"], key="ur_place")
            u_reason = st.text_input("Reason",  placeholder="e.g. No lighting after 9 PM", key="ur_reason")
            u_user   = st.text_input("Your name (optional)", value="Anonymous", key="ur_user")
        with rc2:
            u_lat    = st.text_input("Latitude (custom)",  key="ur_lat")
            u_lon    = st.text_input("Longitude (custom)", key="ur_lon")
            u_radius = st.number_input("Radius (m)", min_value=20, max_value=1000, value=150, step=10)
        if st.button("Submit Report", type="primary"):
            lat, lon, name = None, None, ""
            if u_place not in ("— select —","Custom coordinates"):
                c = CITY_COORDS.get(u_place)
                if c: lat, lon, name = c[0], c[1], u_place
            elif u_lat and u_lon:
                try:
                    ok, msg = validate_coords(float(u_lat), float(u_lon))
                    if ok: lat, lon, name = float(u_lat), float(u_lon), "Custom location"
                    else:  info_card(msg, "danger")
                except ValueError: info_card("Invalid coordinates.", "danger")
            if lat is not None:
                reason = u_reason or "Reported unsafe"
                ts     = datetime.datetime.now().isoformat()
                st.session_state["unsafe_zones"].append({"name":name,"lat":lat,"lon":lon,"radius_m":u_radius,"reason":reason,"ts":ts})
                st.session_state["comments"].append({"place":name,"lat":lat,"lon":lon,"reason":reason,"user":u_user,"ts":ts})
                info_card(f"Report submitted for <b>{name}</b>.", "success")
            else:
                info_card("Select a location or enter custom coordinates.", "warning")
        st.markdown("</div>", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
#  PAGE — SAFETY MODE
# ─────────────────────────────────────────────────────────────────────────────
elif mode == "Safety Mode":
    page_header("Safety Route Evaluator", "Analyse any route's safety before you travel.")

    left, right = st.columns([3, 1], gap="large")

    with right:
        # SOS
        st.markdown(f"""
        <div style="background:rgba(28,9,8,0.70);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);
                    border:1px solid rgba(248,81,73,0.25);border-radius:14px;
                    padding:20px;text-align:center;margin-bottom:14px;">
            <div style="font-size:1.6rem;margin-bottom:8px;">🆘</div>
            <p style="margin:0 0 14px;font-size:0.72rem;font-weight:800;color:#F85149;
                      text-transform:uppercase;letter-spacing:0.1em;">Emergency SOS</p>
        """, unsafe_allow_html=True)
        if st.button("Activate SOS", type="primary", use_container_width=True):
            st.error("SOS activated — alerting nearest police and contacts.")
            st.balloons()
        st.markdown("</div>", unsafe_allow_html=True)

        # Emergency numbers
        st.markdown(f"""
        <div style="{card('16px 18px')}margin-bottom:14px;">
            <p style="font-size:0.62rem;font-weight:800;color:#484F58;text-transform:uppercase;
                      letter-spacing:0.1em;margin-bottom:12px;">Emergency Numbers</p>
            {"".join(f'<div style="display:flex;justify-content:space-between;align-items:center;padding:7px 0;border-bottom:1px solid #21262D;"><span style="font-size:0.84rem;color:#8B949E;">{name}</span><span style="font-size:0.9rem;font-weight:800;color:#F0F6FC;">{num}</span></div>' for name, num in [("Police","100"),("Women Helpline","1091"),("Ambulance","108"),("Fire","101")])}
        </div>""", unsafe_allow_html=True)

        # Tips
        hour_now = datetime.datetime.now().hour
        is_night = hour_now >= 20 or hour_now < 6
        tips = ["Prefer lit, busy streets","Share your live location","Avoid isolated shortcuts","Keep helplines saved"] if is_night else ["Stay on main roads","Be aware of surroundings","Keep phone charged","Trust your instincts"]
        tips_html = "".join(f'<div style="display:flex;gap:8px;align-items:flex-start;padding:5px 0;"><span style="color:#4493F8;flex-shrink:0;margin-top:2px;">→</span><span style="color:#8B949E;font-size:0.84rem;line-height:1.5;">{t}</span></div>' for t in tips)
        mode_label = "🌙 Night Tips" if is_night else "☀️ Day Tips"
        st.markdown(f"""
        <div style="{card('16px 18px')}">
            <p style="font-size:0.62rem;font-weight:800;color:#484F58;text-transform:uppercase;
                      letter-spacing:0.1em;margin-bottom:10px;">{mode_label}</p>
            {tips_html}
        </div>""", unsafe_allow_html=True)

    with left:
        st.markdown(f'<div style="{card()}">', unsafe_allow_html=True)
        section_label("Route Coordinates", mt=0)
        c1, c2 = st.columns(2)
        with c1:
            s_lat = st.number_input("Start Latitude",  value=26.7185, format="%.6f", step=0.001)
            s_lon = st.number_input("Start Longitude", value=88.4160, format="%.6f", step=0.001)
        with c2:
            e_lat = st.number_input("End Latitude",    value=26.7275, format="%.6f", step=0.001)
            e_lon = st.number_input("End Longitude",   value=88.4220, format="%.6f", step=0.001)
        eval_btn = st.button("Evaluate Safety", type="primary", use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

        if eval_btn:
            ok1,m1 = validate_coords(s_lat,s_lon)
            ok2,m2 = validate_coords(e_lat,e_lon)
            if not ok1: info_card(f"Start: {m1}", "danger")
            elif not ok2: info_card(f"End: {m2}", "danger")
            else:
                with st.spinner("Analysing route safety…"):
                    route_pts = interpolate((s_lat,s_lon),(e_lat,e_lon),steps=20)
                    segs      = segment_scores(route_pts)
                    avg       = compute_safety_score(route_pts)
                    details   = get_route_safety_details(route_pts)
                    dist_m    = geodesic((s_lat,s_lon),(e_lat,e_lon)).meters
                    _, ps_dist = nearest_police_station(s_lat,s_lon)

                sm1,sm2,sm3 = st.columns(3)
                sm1.metric("Safety Score",   f"{avg:.2f} / 1.0", delta=f"{avg-0.8:+.2f}")
                sm2.metric("Route Distance", f"{dist_m:.0f} m")
                sm3.metric("Nearest Police", f"{ps_dist:.0f} m")

                if avg >= 0.65:   info_card(f"Score <b>{avg:.2f}</b> — route is generally safe.", "success")
                elif avg >= 0.40: info_card(f"Moderate risk (score <b>{avg:.2f}</b>). Stay alert.", "warning")
                else:             info_card(f"High risk (score <b>{avg:.2f}</b>). Consider a different path.", "danger")
                if details["passes_danger_zones"]:
                    info_card("Route passes through: <b>" + ", ".join(d["name"] for d in details["passes_danger_zones"]) + "</b>", "danger")
                if details.get("crime_proximity"):
                    info_card("Route passes within 300 m of a recorded crime location.", "warning")

                section_label("Segment Safety Breakdown")
                seg_df = pd.DataFrame({"Segment":[f"{i+1}" for i in range(len(segs))],"Score":segs,
                    "Risk":["Low" if s>0.65 else("Medium" if s>0.40 else "High") for s in segs]})
                fig = px.bar(seg_df, x="Segment", y="Score", color="Risk",
                    color_discrete_map={"Low":"#3FB950","Medium":"#E3B341","High":"#F85149"}, range_y=[0,1.1])
                fig.update_layout(paper_bgcolor="rgba(22,27,34,0)", plot_bgcolor="rgba(22,27,34,0)",
                    font=dict(family="Inter",color="#8B949E"),
                    xaxis=dict(showgrid=False,zeroline=False,title="",color="#6E7681"),
                    yaxis=dict(showgrid=True,gridcolor="#21262D",zeroline=False,title="Safety Score",color="#6E7681"),
                    showlegend=True, height=220, margin=dict(l=0,r=0,t=8,b=0),
                    legend=dict(orientation="h",yanchor="bottom",y=1.02,font=dict(color="#8B949E")))
                fig.update_traces(marker_line_width=0, width=0.65)
                st.plotly_chart(fig, use_container_width=True)

                section_label("Safety Map")
                ctr = [(s_lat+e_lat)/2,(s_lon+e_lon)/2]
                sm = base_map(ctr[0],ctr[1],zoom=15)
                for i,(a,b) in enumerate(zip(route_pts[:-1],route_pts[1:])):
                    sc = segs[i] if i<len(segs) else avg
                    folium.PolyLine([[a[0],a[1]],[b[0],b[1]]],color=color_for_score(sc),weight=6,opacity=0.85,tooltip=f"Safety: {sc:.2f}").add_to(sm)
                for dz in DANGER_ZONES:
                    folium.Polygon([[pt[0],pt[1]] for pt in dz["polygon"]],color="#F85149",fill=True,fill_color="#F85149",fill_opacity=0.25,tooltip=dz["name"]).add_to(sm)
                for z in st.session_state["unsafe_zones"]:
                    folium.Circle([z["lat"],z["lon"]],radius=z.get("radius_m",150),color="#E3B341",fill=True,fill_color="#E3B341",fill_opacity=0.2,tooltip=z["name"]).add_to(sm)
                for ps in POLICE_STATIONS:
                    folium.Marker([ps[0],ps[1]],tooltip="Police Station",icon=folium.Icon(color="blue",icon="info-sign")).add_to(sm)
                for sl in STREET_LIGHTS:
                    c = "#E3B341" if sl[2] in("LED","Sodium") else "#484F58"
                    folium.CircleMarker([sl[0],sl[1]],radius=5,color=c,fill=True,fill_color=c,fill_opacity=0.85,tooltip=f"Light ({sl[2]})").add_to(sm)
                for cp in CRIME_POINTS:
                    folium.CircleMarker([cp[0],cp[1]],radius=7,color="#F85149",fill=True,fill_color="#F85149",fill_opacity=0.7,tooltip="Crime incident").add_to(sm)
                folium.Marker([s_lat,s_lon],tooltip="Start",icon=folium.Icon(color="green",icon="home")).add_to(sm)
                folium.Marker([e_lat,e_lon],tooltip="Destination",icon=folium.Icon(color="red",icon="flag")).add_to(sm)
                legend = '<div style="position:fixed;bottom:20px;left:20px;z-index:9999;background:rgba(22,27,34,0.82);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);padding:12px 16px;border-radius:10px;border:1px solid rgba(255,255,255,0.08);font-size:12px;line-height:2;box-shadow:0 8px 32px rgba(0,0,0,0.6);color:#8B949E;"><b style="font-size:11px;letter-spacing:.08em;color:#C9D1D9;">LEGEND</b><br><span style="color:#3FB950;">━━</span> Safe &nbsp;<span style="color:#E3B341;">━━</span> Moderate &nbsp;<span style="color:#F85149;">━━</span> High Risk<br><span style="color:#4493F8;">●</span> Police &nbsp;<span style="color:#E3B341;">●</span> Street light &nbsp;<span style="color:#F85149;">●</span> Crime</div>'
                sm.get_root().html.add_child(folium.Element(legend))
                map_wrap_open(); st_folium(sm, height=460, width=None, key="safety_map"); map_wrap_close()
        else:
            empty_state("🛡️","Enter route coordinates","Input start and end GPS coordinates, then click Evaluate Safety.")


# ─────────────────────────────────────────────────────────────────────────────
#  PAGE — COMMUNITY SAFETY
# ─────────────────────────────────────────────────────────────────────────────
elif mode == "Community Safety":
    page_header("Community Safety Board",
                "Report unsafe locations, share your experience, and vote on reports from others.")

    reports = st.session_state["community_reports"]

    # Metrics row
    total_r = len(reports)
    high_r  = sum(1 for r in reports if report_color_info(r)[1] == "High Risk")
    mod_r   = sum(1 for r in reports if report_color_info(r)[1] == "Moderate Risk")
    safe_r  = sum(1 for r in reports if report_color_info(r)[1] == "Community Safe")
    total_v = sum(r.get("unsafe_votes",0)+r.get("safe_votes",0)+len(r.get("threads",[])) for r in reports)

    m1,m2,m3,m4 = st.columns(4)
    m1.metric("Total Reports",   total_r)
    m2.metric("High Risk",       high_r)
    m3.metric("Moderate Risk",   mod_r)
    m4.metric("Community Safe",  safe_r)

    st.markdown("---")

    # Map
    section_label("Live Crowd-sourced Safety Map", mt=0)
    cm = base_map(26.728, 88.400, zoom=13)
    for rep in reports:
        col, lbl, ratio = report_color_info(rep)
        th = rep.get("threads",[])
        u  = rep.get("unsafe_votes",0)+sum(1 for t in th if t["vote"]=="unsafe")
        s  = rep.get("safe_votes",0)+sum(1 for t in th if t["vote"]=="safe")
        popup = (f'<div style="font-family:Inter,sans-serif;min-width:190px;padding:2px;">'
                 f'<b style="color:{col};font-size:11px;">{lbl.upper()}</b><br>'
                 f'<b style="font-size:13px;color:#111;">{rep["place_name"]}</b><br>'
                 f'<span style="color:#555;font-size:11px;">{rep["description"][:80]}…</span><br><br>'
                 f'<span style="color:#c00;font-weight:600;">⚠ {u}</span> &nbsp;'
                 f'<span style="color:#060;font-weight:600;">✓ {s}</span> &nbsp;'
                 f'<span style="color:#369;">💬 {len(th)}</span></div>')
        folium.CircleMarker([rep["lat"],rep["lon"]], radius=20, color=col, weight=1,
            fill=True, fill_color=col, fill_opacity=0.1).add_to(cm)
        folium.CircleMarker([rep["lat"],rep["lon"]], radius=8, color=col, weight=2,
            fill=True, fill_color=col, fill_opacity=0.95,
            popup=folium.Popup(popup, max_width=230),
            tooltip=f"{lbl}: {rep['place_name']}").add_to(cm)

    map_wrap_open()
    st_folium(cm, height=380, width=None, key="community_map")
    map_wrap_close()

    # Legend strip
    st.markdown("""
    <div style="display:flex;gap:20px;padding:10px 16px;
                background:rgba(22,27,34,0.60);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);
                border:1px solid rgba(255,255,255,0.07);border-radius:10px;margin:10px 0 26px;
                align-items:center;flex-wrap:wrap;">
        <span style="font-size:0.62rem;font-weight:800;color:#484F58;
                     text-transform:uppercase;letter-spacing:0.1em;">Legend</span>
        <span style="display:flex;align-items:center;gap:6px;">
            <span style="width:10px;height:10px;background:#F85149;border-radius:50%;"></span>
            <span style="font-size:0.8rem;color:#C9D1D9;font-weight:600;">High Risk</span>
            <span style="font-size:0.73rem;color:#484F58;">&gt;65% unsafe</span>
        </span>
        <span style="display:flex;align-items:center;gap:6px;">
            <span style="width:10px;height:10px;background:#F0883E;border-radius:50%;"></span>
            <span style="font-size:0.8rem;color:#C9D1D9;font-weight:600;">Moderate Risk</span>
            <span style="font-size:0.73rem;color:#484F58;">mixed views</span>
        </span>
        <span style="display:flex;align-items:center;gap:6px;">
            <span style="width:10px;height:10px;background:#E3B341;border-radius:50%;"></span>
            <span style="font-size:0.8rem;color:#C9D1D9;font-weight:600;">Community Safe</span>
            <span style="font-size:0.73rem;color:#484F58;">&lt;35% unsafe</span>
        </span>
        <span style="margin-left:auto;font-size:0.73rem;color:#484F58;">{total_v} total votes</span>
    </div>""".format(total_v=total_v), unsafe_allow_html=True)

    # Two-column layout
    feed_col, form_col = st.columns([11, 7], gap="large")

    # ── FEED ──────────────────────────────────────────────────────────────────
    with feed_col:
        sorted_reports = sorted(reports, key=lambda r: report_color_info(r)[2], reverse=True)
        section_label(f"{total_r} Reports  ·  sorted by risk level", mt=0)

        for rep in sorted_reports:
            col, lbl, ratio = report_color_info(rep)
            th      = rep.get("threads", [])
            u_count = rep.get("unsafe_votes",0) + sum(1 for t in th if t["vote"]=="unsafe")
            s_count = rep.get("safe_votes",0)   + sum(1 for t in th if t["vote"]=="safe")
            ts_d    = rep["timestamp"][:10]
            rid     = rep["id"]

            # Card
            bar_html = vote_bar_html(u_count, s_count, col)
            st.markdown(f"""
            <div style="background:rgba(22,27,34,0.60);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);
                        border:1px solid rgba(255,255,255,0.07);border-radius:14px;
                        border-left:3px solid {col};margin-bottom:6px;overflow:hidden;">
                <div style="padding:18px 20px 14px;">
                    <div style="display:flex;justify-content:space-between;align-items:flex-start;
                                margin-bottom:10px;">
                        <div style="display:flex;flex-direction:column;gap:8px;">
                            {risk_badge(lbl, col)}
                            <span style="font-size:1.05rem;font-weight:800;color:#F0F6FC;
                                         letter-spacing:-0.015em;line-height:1.2;">
                                {rep["place_name"]}
                            </span>
                        </div>
                        <span style="font-size:0.72rem;color:#484F58;white-space:nowrap;
                                     margin-left:14px;margin-top:2px;flex-shrink:0;">{ts_d}</span>
                    </div>
                    <p style="margin:0 0 4px;font-size:0.855rem;color:#8B949E;line-height:1.6;">
                        {rep["description"]}
                    </p>
                    {bar_html}
                    <div style="display:flex;gap:12px;align-items:center;font-size:0.78rem;
                                padding-top:6px;">
                        <span style="color:#484F58;">
                            Reported by <b style="color:#6E7681;">{rep["reporter"]}</b>
                        </span>
                        <span style="color:#30363D;">·</span>
                        <span style="color:#4493F8;font-weight:600;">💬 {len(th)} replies</span>
                    </div>
                </div>
            </div>""", unsafe_allow_html=True)

            # Vote buttons
            vb1, vb2, _ = st.columns([5, 5, 2])
            with vb1:
                if st.button(f"⚠  Unsafe here  ({u_count})", key=f"uv_{rid}",
                             use_container_width=True):
                    for r in st.session_state["community_reports"]:
                        if r["id"] == rid: r["unsafe_votes"] += 1; break
                    st.rerun()
            with vb2:
                if st.button(f"✓  Feels safe  ({s_count})", key=f"sv_{rid}",
                             use_container_width=True):
                    for r in st.session_state["community_reports"]:
                        if r["id"] == rid: r["safe_votes"] += 1; break
                    st.rerun()

            # Thread
            with st.expander(f"💬  {len(th)} repl{'ies' if len(th)!=1 else 'y'}  —  read & reply", expanded=False):
                if th:
                    for t in th:
                        t_col  = "#F85149" if t["vote"]=="unsafe" else "#3FB950"
                        t_lbl  = "UNSAFE"  if t["vote"]=="unsafe" else "SAFE"
                        av_col = avatar_color(t["user"])
                        av_let = t["user"][0].upper()
                        t_ts   = t["timestamp"][:10]
                        st.markdown(f"""
                        <div style="display:flex;gap:12px;align-items:flex-start;
                                    padding:13px 0;border-bottom:1px solid #21262D;">
                            <div style="width:34px;height:34px;border-radius:50%;
                                        background:{av_col}22;border:1.5px solid {av_col}44;
                                        display:flex;align-items:center;justify-content:center;
                                        font-size:0.875rem;font-weight:800;color:{av_col};
                                        flex-shrink:0;">{av_let}</div>
                            <div style="flex:1;min-width:0;">
                                <div style="display:flex;gap:8px;align-items:center;
                                            margin-bottom:5px;flex-wrap:wrap;">
                                    <span style="font-weight:700;font-size:0.855rem;
                                                 color:#C9D1D9;">{t["user"]}</span>
                                    <span style="font-size:0.6rem;font-weight:800;
                                                 color:{t_col};background:{t_col}1A;
                                                 border:1px solid {t_col}33;padding:1px 7px;
                                                 border-radius:20px;letter-spacing:0.08em;">
                                        {t_lbl}
                                    </span>
                                    <span style="font-size:0.72rem;color:#484F58;">{t_ts}</span>
                                </div>
                                <p style="margin:0;font-size:0.855rem;color:#8B949E;
                                          line-height:1.55;">{t["text"]}</p>
                            </div>
                        </div>""", unsafe_allow_html=True)
                else:
                    empty_state("💬", "No replies yet", "Be the first to share your experience about this location.")

                # Reply form
                st.markdown('<div style="margin-top:16px;">', unsafe_allow_html=True)
                with st.form(key=f"reply_{rid}", clear_on_submit=True):
                    rf1, rf2 = st.columns([3, 2])
                    with rf1:
                        r_user = st.text_input("Your name", placeholder="Name or alias", key=f"ru_{rid}")
                    with rf2:
                        r_vote = st.selectbox("Your verdict", ["Unsafe", "Safe"], key=f"rv_{rid}")
                    r_text = st.text_area("Your experience",
                        placeholder="What did you see or experience? When, how often, any details that help the community.",
                        height=80, key=f"rt_{rid}")
                    if st.form_submit_button("Post Reply", use_container_width=True):
                        if r_text.strip():
                            for r in st.session_state["community_reports"]:
                                if r["id"] == rid:
                                    r["threads"].append({
                                        "user":      r_user.strip() or "Anonymous",
                                        "text":      r_text.strip(),
                                        "vote":      r_vote.lower(),
                                        "timestamp": datetime.datetime.now().isoformat(),
                                    }); break
                            st.rerun()
                        else:
                            st.warning("Write something before posting.")
                st.markdown("</div>", unsafe_allow_html=True)

            st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)

    # ── SUBMIT FORM ────────────────────────────────────────────────────────────
    with form_col:
        section_label("Report a New Location", mt=0)

        # Form card
        st.markdown(f'<div style="{card()}">', unsafe_allow_html=True)

        st.markdown('<p style="font-size:0.855rem;color:#6E7681;margin:0 0 14px;line-height:1.5;">'
                    'Search a place or enter coordinates, then describe what you experienced.</p>',
                    unsafe_allow_html=True)

        rep_q = st.text_input("Search place", placeholder="e.g. Market Road, Siliguri", key="rep_search_q")
        if rep_q:
            with st.spinner("Finding…"):
                rep_geo = geocode(rep_q)
            if rep_geo:
                st.session_state["rep_geocoded"] = rep_geo
                info_card(rep_geo["address"][:70], "success")
            else:
                st.session_state["rep_geocoded"] = None
                info_card("Not found — enter coordinates below.", "warning")

        geo = st.session_state.get("rep_geocoded") or {}
        c1, c2 = st.columns(2)
        with c1: new_lat = st.number_input("Latitude",  value=float(geo.get("lat", 26.7280)), format="%.5f", step=0.001, key="new_rep_lat")
        with c2: new_lon = st.number_input("Longitude", value=float(geo.get("lon", 88.4000)), format="%.5f", step=0.001, key="new_rep_lon")

        st.markdown('<div style="height:2px"></div>', unsafe_allow_html=True)
        rep_name = st.text_input("Location name", value=rep_q or "",
                                  placeholder="Short recognisable name", key="new_rep_name")
        rep_desc = st.text_area("What happened?",
            placeholder="Describe what made this place feel unsafe — time of day, what you experienced, how often it happens.",
            height=108, key="new_rep_desc")
        rep_user = st.text_input("Your name", value="Anonymous", key="new_rep_user")

        if st.button("Submit Report", type="primary", use_container_width=True, key="submit_new_rep"):
            if rep_name.strip() and rep_desc.strip():
                ok, msg = validate_coords(new_lat, new_lon)
                if ok:
                    st.session_state["community_reports"].append({
                        "id":           uuid.uuid4().hex[:8],
                        "place_name":   rep_name.strip(),
                        "lat": new_lat, "lon": new_lon,
                        "description":  rep_desc.strip(),
                        "reporter":     rep_user.strip() or "Anonymous",
                        "timestamp":    datetime.datetime.now().isoformat(),
                        "unsafe_votes": 1, "safe_votes": 0, "threads": [],
                    })
                    st.session_state["rep_geocoded"] = None
                    info_card(f"Report for <b>{rep_name.strip()}</b> submitted and visible on the map!", "success")
                    st.rerun()
                else:
                    info_card(msg, "danger")
            else:
                info_card("Fill in both the location name and description.", "warning")

        st.markdown("</div>", unsafe_allow_html=True)

        # How it works
        st.markdown(f"""
        <div style="{card('16px 18px')}margin-top:0;">
            <p style="font-size:0.62rem;font-weight:800;color:#484F58;text-transform:uppercase;
                      letter-spacing:0.1em;margin-bottom:14px;">How Risk Levels Work</p>
            <div style="display:flex;flex-direction:column;gap:12px;">
                <div style="display:flex;gap:12px;align-items:flex-start;">
                    <span style="width:10px;height:10px;background:#F85149;border-radius:50%;
                                 flex-shrink:0;margin-top:4px;"></span>
                    <div>
                        <span style="font-size:0.84rem;font-weight:700;color:#C9D1D9;">High Risk</span>
                        <p style="margin:3px 0 0;font-size:0.78rem;color:#6E7681;line-height:1.5;">
                            &gt;65% of votes say unsafe. Avoid if possible, especially at night.
                        </p>
                    </div>
                </div>
                <div style="display:flex;gap:12px;align-items:flex-start;">
                    <span style="width:10px;height:10px;background:#F0883E;border-radius:50%;
                                 flex-shrink:0;margin-top:4px;"></span>
                    <div>
                        <span style="font-size:0.84rem;font-weight:700;color:#C9D1D9;">Moderate Risk</span>
                        <p style="margin:3px 0 0;font-size:0.78rem;color:#6E7681;line-height:1.5;">
                            Mixed opinions. Exercise caution, especially at night.
                        </p>
                    </div>
                </div>
                <div style="display:flex;gap:12px;align-items:flex-start;">
                    <span style="width:10px;height:10px;background:#E3B341;border-radius:50%;
                                 flex-shrink:0;margin-top:4px;"></span>
                    <div>
                        <span style="font-size:0.84rem;font-weight:700;color:#C9D1D9;">Community Safe</span>
                        <p style="margin:3px 0 0;font-size:0.78rem;color:#6E7681;line-height:1.5;">
                            Majority say it's safe now. Original concern may be resolved.
                        </p>
                    </div>
                </div>
            </div>
            <div style="margin-top:14px;padding-top:12px;border-top:1px solid #21262D;
                        font-size:0.76rem;color:#484F58;line-height:1.6;">
                Risk level updates <b style="color:#6E7681;">live</b> as votes and replies come in.
                A location moves red → orange → yellow as the community reports it safer.
            </div>
        </div>""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
#  PAGE — DASHBOARD
# ─────────────────────────────────────────────────────────────────────────────
elif mode == "Dashboard":
    page_header("City Operations Dashboard", "Real-time overview of the smart city network.")

    t_level, t_label, t_color = traffic_now()
    k1,k2,k3,k4 = st.columns(4)
    k1.metric("City Locations",    len(CITY_COORDS))
    k2.metric("Road Connections",  len(ROADS))
    k3.metric("Unsafe Zones",      len(st.session_state["unsafe_zones"]))
    k4.metric("Community Reports", len(st.session_state["community_reports"]))

    st.markdown("---")
    cl, cr = st.columns(2, gap="large")

    _cl = dict(paper_bgcolor="rgba(22,27,34,0)", plot_bgcolor="rgba(22,27,34,0)",
               font=dict(family="Inter", color="#8B949E"),
               margin=dict(l=0,r=0,t=8,b=0), height=260, showlegend=False)

    with cl:
        section_label("Traffic Load — 24 Hours", mt=0)
        hours = list(range(24))
        tvals  = [0.9 if(8<=h<=11 or 17<=h<=20) else(0.5 if(7<=h<8 or 11<h<=16) else 0.2) for h in hours]
        colors = ["#F85149" if v>=0.8 else("#E3B341" if v>=0.4 else "#3FB950") for v in tvals]
        fig_t = go.Figure(go.Bar(x=hours, y=tvals, marker_color=colors,
                                  hovertemplate="%{x}:00 — %{y:.0%}<extra></extra>"))
        fig_t.add_vline(x=datetime.datetime.now().hour, line_dash="dash",
                         line_color="#4493F8", annotation_text="Now",
                         annotation_font_color="#4493F8")
        fig_t.update_layout(**_cl,
            xaxis=dict(showgrid=False, zeroline=False, title="Hour",
                       tickmode="linear", dtick=2, color="#6E7681"),
            yaxis=dict(showgrid=True, gridcolor="#21262D", zeroline=False,
                       tickformat=".0%", range=[0,1.1], color="#6E7681"))
        fig_t.update_traces(marker_line_width=0)
        st.markdown(f'<div style="{card("18px 20px")}">', unsafe_allow_html=True)
        st.plotly_chart(fig_t, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with cr:
        section_label("Road Network Graph", mt=0)
        ex,ey,mx,my,mt_txt = [],[],[],[],[]
        for (u,v),d in ROADS.items():
            if u in CITY_COORDS and v in CITY_COORDS:
                uc,vc = CITY_COORDS[u], CITY_COORDS[v]
                ex += [uc[1],vc[1],None]; ey += [uc[0],vc[0],None]
                mx.append((uc[1]+vc[1])/2); my.append((uc[0]+vc[0])/2)
                mt_txt.append(f"{d:.0f}km")
        nodes = list(CITY_COORDS.keys())
        fig_n = go.Figure()
        fig_n.add_trace(go.Scatter(x=ex, y=ey, mode="lines",
            line=dict(width=1.5, color="#30363D"), hoverinfo="none"))
        fig_n.add_trace(go.Scatter(x=mx, y=my, mode="text", text=mt_txt,
            textfont=dict(size=8, color="#484F58"), hoverinfo="none"))
        fig_n.add_trace(go.Scatter(
            x=[CITY_COORDS[n][1] for n in nodes], y=[CITY_COORDS[n][0] for n in nodes],
            mode="markers+text", text=nodes, textposition="top center",
            textfont=dict(size=9, color="#8B949E"),
            marker=dict(size=10, color="#4493F8", line=dict(width=2, color="#0D1117")),
            hoverinfo="text"))
        fig_n.update_layout(**_cl,
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False))
        st.markdown(f'<div style="{card("18px 20px")}">', unsafe_allow_html=True)
        st.plotly_chart(fig_n, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("---")
    tl2, tr2 = st.columns(2, gap="large")

    with tl2:
        section_label("Unsafe Zones", mt=0)
        if st.session_state["unsafe_zones"]:
            df_uz = pd.DataFrame([{
                "Name": z["name"], "Reason": z["reason"],
                "Lat": round(z["lat"],5), "Lon": round(z["lon"],5),
                "Radius (m)": z.get("radius_m",150), "Date": z.get("ts","")[:10],
            } for z in st.session_state["unsafe_zones"]])
            st.dataframe(df_uz, use_container_width=True, hide_index=True, height=240)
        else:
            empty_state("✅", "No unsafe zones", "The city network is clear.")

    with tr2:
        section_label("Community Reports", mt=0)
        if st.session_state["comments"]:
            df_cr = pd.DataFrame([{
                "Location": c["place"], "Report": c["reason"],
                "By": c["user"], "Time": c["ts"][:16],
            } for c in reversed(st.session_state["comments"])])
            st.dataframe(df_cr, use_container_width=True, hide_index=True, height=240)
        else:
            empty_state("📝", "No reports yet", "Community reports will appear here.")

    if st.session_state["unsafe_zones"]:
        st.markdown("---")
        section_label("Unsafe Zones — City Overview", mt=0)
        dm = base_map(26.72, 88.40, zoom=13)
        for z in st.session_state["unsafe_zones"]:
            folium.Circle([z["lat"],z["lon"]], radius=z.get("radius_m",150),
                color="#F85149", fill=True, fill_color="#F85149", fill_opacity=0.2,
                tooltip=f"{z['name']}: {z['reason']}").add_to(dm)
            folium.Marker([z["lat"],z["lon"]], tooltip=z["name"],
                icon=folium.Icon(color="red", icon="exclamation-sign")).add_to(dm)
        for loc,(lat,lon) in CITY_COORDS.items():
            folium.CircleMarker([lat,lon], radius=5, color="#4493F8",
                fill=True, fill_color="#4493F8", fill_opacity=0.7, tooltip=loc).add_to(dm)
        map_wrap_open()
        st_folium(dm, height=360, width=None, key="dash_map")
        map_wrap_close()

# ─────────────────────────────────────────────────────────────────────────────
#  FOOTER
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("---")
st.caption("SmartTravel · E-Pravas  ·  PM SHRI Kendriya Vidyalaya AFS Bagdogra  ·  Smart City Navigation & Safety Platform")
