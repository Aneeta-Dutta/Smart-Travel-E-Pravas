# smart_travel_app.py
import streamlit as st
import pandas as pd
import numpy as np
import datetime
import math
import pydeck as pdk
import folium
import uuid
import time
from streamlit_folium import st_folium
from gtts import gTTS
import base64
from heapq import heappush, heappop
from geopy.distance import geodesic
from shapely.geometry import LineString, Point

# --- IMPORT FROM YOUR NEW MODULE ---
from safety_module import (
    DANGER_ZONES, POLICE_STATIONS, STREET_LIGHTS,
    compute_safety_score, point_in_danger_zones, color_for_score
)
from theme_manager import set_dynamic_background

# ------------ BASIC CONFIG (Must remain at top) ------------
st.set_page_config(layout="wide", page_title="SmartTravel - City")

# ------------ BASIC CONFIG ------------
st.set_page_config(
    page_title="SmartTravel - City",
    page_icon=None,
    layout="wide"
)

# --- NEW: APPLY DYNAMIC BACKGROUND ---
bg_css, current_season = set_dynamic_background()
st.markdown(bg_css, unsafe_allow_html=True)
# -------------------------------------

# Header
st.markdown(
    f"""
    <h1 style='margin-bottom:2px;'>SmartTravel - City</h1>
    <h4 style='margin-top:0px;'>PM SHRI Kendriya Vidyalaya AFS Bagdogra</h4>
    <p style='font-size: 0.9em; color: #444;'>Current Season Theme: <b>{current_season}</b></p>
    """,
    unsafe_allow_html=True
)
st.markdown("---")

# Header
st.markdown(
    """
    <h1 style='margin-bottom:2px;'>SmartTravel - City</h1>
    <h4 style='margin-top:0px;'>PM SHRI Kendriya Vidyalaya AFS Bagdogra</h4>
    """,
    unsafe_allow_html=True
)
st.markdown("---")

# ------------ SAMPLE DATA ------------
CITY_LOCATIONS = [
    "City Center", "Railway Station", "Shopping Mall",
    "IT Park", "Airport", "University", "Bus Terminal"
]

ROADS = {
    ("City Center", "Railway Station"): 4,
    ("City Center", "Shopping Mall"): 3,
    ("City Center", "IT Park"): 6,
    ("Railway Station", "Bus Terminal"): 2,
    ("Railway Station", "Shopping Mall"): 3,
    ("Shopping Mall", "University"): 4,
    ("IT Park", "University"): 5,
    ("IT Park", "Airport"): 8,
    ("Bus Terminal", "University"): 6,
    ("University", "Airport"): 7,
}

CITY_COORDS = {
    "City Center": (26.728, 88.40),
    "Railway Station": (26.72, 88.42),
    "Shopping Mall": (26.732, 88.41),
    "IT Park": (26.70, 88.43),
    "Airport": (26.68, 88.33),
    "University": (26.72, 88.39),
    "Bus Terminal": (26.74, 88.38),
}

# Pre-seeded unsafe zones (can be added by users)
PRESAFE_UNSAFE_ZONES = [
    {"name": "Dark Alley", "lat": 26.725, "lon": 88.405, "radius_m": 120, "reason": "poor lighting"},
    {"name": "Old Overpass", "lat": 26.718, "lon": 88.415, "radius_m": 180, "reason": "known muggings reported"},
]

# ------------ SESSION STATE INIT ------------
if "custom_places" not in st.session_state:
    st.session_state["custom_places"] = {}  # name -> (lat, lon)

if "unsafe_zones" not in st.session_state:
    st.session_state["unsafe_zones"] = PRESAFE_UNSAFE_ZONES.copy()

if "comments" not in st.session_state:
    st.session_state["comments"] = []  # list of dicts: {place/name, lat, lon, reason, user, ts}

# ------------ HELPER FUNCTIONS ------------

def build_graph():
    graph = {loc: {} for loc in list(CITY_LOCATIONS) + list(st.session_state["custom_places"].keys())}
    # initialize with all nodes present in coords
    for (u, v), d in ROADS.items():
        graph.setdefault(u, {})
        graph.setdefault(v, {})
        graph[u][v] = float(d)
        graph[v][u] = float(d)
    return graph


def dijkstra(graph, start, end, banned_edges=None):
    if banned_edges is None:
        banned_edges = set()
    dist = {node: math.inf for node in graph}
    prev = {node: None for node in graph}
    dist[start] = 0
    pq = [(0, start)]
    visited = set()

    while pq:
        d_u, u = heappop(pq)
        if u in visited:
            continue
        visited.add(u)
        if u == end:
            break
        for v, weight in graph.get(u, {}).items():
            if (u, v) in banned_edges:
                continue
            alt = d_u + weight
            if alt < dist[v]:
                dist[v] = alt
                prev[v] = u
                heappush(pq, (alt, v))

    if dist[end] == math.inf:
        return [], math.inf

    path = []
    node = end
    while node:
        path.append(node)
        node = prev[node]
    return path[::-1], dist[end]


def current_traffic_level_numeric():
    """Return numeric traffic 0..1 based on hour (used to color routes)."""
    hour = datetime.datetime.now().hour
    if 8 <= hour <= 11 or 17 <= hour <= 20:
        return 0.9
    if 7 <= hour < 8 or 11 < hour <= 16:
        return 0.5
    return 0.2


def speak_text(text):
    try:
        tts = gTTS(text=text, lang='en')
        tts.save("voice.mp3")
        audio_bytes = open("voice.mp3", "rb").read()
        audio_b64 = base64.b64encode(audio_bytes).decode()
        audio_html = f"""
            <audio autoplay controls>
            <source src="data:audio/mp3;base64,{audio_b64}" type="audio/mp3">
            </audio>
        """
        st.markdown(audio_html, unsafe_allow_html=True)
    except Exception as e:
        st.warning("Voice guidance not available: " + str(e))


def search_places(query):
    """Search existing and custom places by substring (case-insensitive). Return matches."""
    q = query.strip().lower()
    if not q:
        return []
    matches = []
    all_places = list(CITY_LOCATIONS) + list(st.session_state["custom_places"].keys())
    for p in all_places:
        if q in p.lower():
            matches.append(p)
    return matches

def get_coords(place):
    if place in CITY_COORDS:
        return CITY_COORDS[place]
    return st.session_state["custom_places"].get(place, None)


def add_custom_place(name, lat, lon):
    st.session_state["custom_places"][name] = (float(lat), float(lon))


def add_unsafe_zone(name, lat, lon, radius_m, reason):
    zone = {"name": name, "lat": float(lat), "lon": float(lon), "radius_m": float(radius_m), "reason": reason}
    st.session_state["unsafe_zones"].append(zone)


def add_comment(place_name, lat, lon, reason, user="anonymous"):
    entry = {"place": place_name, "lat": float(lat), "lon": float(lon), "reason": reason, "user": user, "ts": datetime.datetime.now().isoformat()}
    st.session_state["comments"].append(entry)
    
def simple_k_routes(graph, start, end, K=3):
    """Generate up to K different routes by re-running dijkstra and penalizing edges used in previous routes."""
    results = []
    banned = set()
    penalty_factor = 10.0
    base_graph = {u: dict(vs) for u, vs in graph.items()}
    for k in range(K):
        path, dist = dijkstra(base_graph, start, end, banned_edges=banned)
        if not path:
            break
        results.append((path, dist))
        # increase weights on edges used to discourage exact same path
        for a, b in zip(path[:-1], path[1:]):
            # penalize in base_graph (both directions if present)
            if b in base_graph.get(a, {}):
                base_graph[a][b] = base_graph[a][b] * penalty_factor + 0.001
            if a in base_graph.get(b, {}):
                base_graph[b][a] = base_graph[b][a] * penalty_factor + 0.001
        # also mark the exact edges in banned (so next iteration won't reuse those edges if needed)
        for a, b in zip(path[:-1], path[1:]):
            banned.add((a, b))
        # small penalty increment to increase variety next iteration
    return results

def traffic_to_rgb(t):
    """Map 0..1 traffic to [r,g,b] (green->yellow->red)."""
    t = max(0.0, min(1.0, t))
    if t <= 0.5:
        r = int(400 * t)
        g = 200
        b = 0
    else:
        r = 200
        g = int(400 * (1 - t))
        b = 0
    return [r, g, b]

# ==========================================
#        NEW SAFETY LOGIC HELPERS
# ==========================================
def interpolate_route(start, end, steps=20):
    (s_lat, s_lon), (e_lat, e_lon) = start, end
    return [
        (s_lat + (e_lat - s_lat) * i / steps, s_lon + (e_lon - s_lon) * i / steps)
        for i in range(steps + 1)
    ]

def per_segment_scores(route_coords, window=3):
    seg_scores = []
    n = len(route_coords)
    for i in range(n - 1):
        window_coords = route_coords[max(0, i - window): min(n, i + window + 1)]
        score = compute_safety_score(window_coords)
        seg_scores.append(score)
    return seg_scores

# ==========================================
#               MAIN UI
# ==========================================

# Sidebar
mode = st.sidebar.radio(
    "Navigate",
    ["Smart Navigation", "Live Map View", "Female Safety Mode", "Official Dashboard"]
)

if mode == "Smart Navigation":
    st.subheader("Route Finder")
    # ... [Your existing Smart Navigation Code] ...
    graph = build_graph()
    all_places = list(CITY_LOCATIONS) + list(st.session_state["custom_places"].keys())

    col1, col2 = st.columns(2)
    with col1:
        start = st.selectbox("Starting", all_places)
    with col2:
        end = st.selectbox("Destination", all_places)

    traffic = current_traffic_level_numeric()
    traffic_text = "High" if traffic >= 0.8 else ("Medium" if traffic >= 0.4 else "Low")
    st.info(f"Traffic Level (approx): {traffic_text}")
    if st.button("Find Route"):
        routes = simple_k_routes(graph, start, end, K=3)
        if not routes:
            st.error("No route found.")
        else:
            # show routes in text and speak top route
            for idx, (path, dist) in enumerate(routes):
                st.success(f"Route {idx+1}: {' -> '.join(path)}  |  Cost: {dist:.1f}")
            # Voice Guidance for best route
            best_path = routes[0][0]
            voice_script = f"Follow this route: {' then go to '.join(best_path)}"
            speak_text(voice_script)
    

# ========== Live Map ==========
elif mode == "Live Map View":
    st.subheader("Interactive Map — Search, Routes & Unsafe Zones")

    # Search and add custom place
    st.markdown("#### Search / Add Place")
    search_col1, search_col2, search_col3 = st.columns([2, 2, 1])
    with search_col1:
        query = st.text_input("Search places (type to filter)", "")
        matches = search_places(query) if query else []
        if matches:
            st.write("Matches:")
            for m in matches[:10]:
                st.write("• " + m)
    with search_col2:
        # quick add: user can add new place by name + coords
        new_name = st.text_input("Add custom place name (exact)", value="", key="new_place_name")
        new_lat = st.text_input("Latitude (e.g. 26.72)", value="", key="new_place_lat")
        new_lon = st.text_input("Longitude (e.g. 88.40)", value="", key="new_place_lon")
        if st.button("Add custom place"):
            if new_name and new_lat and new_lon:
                try:
                    add_custom_place(new_name, float(new_lat), float(new_lon))
                    st.success(f"Added custom place '{new_name}'")
                except Exception as e:
                    st.error("Invalid coordinates: " + str(e))
            else:
                st.error("Provide name, latitude and longitude to add.")

# All available places for selection (base + custom)
    all_places = list(CITY_LOCATIONS) + list(st.session_state["custom_places"].keys())

    # Select origin/destination (also allow selecting from search matches if present)
    col_a, col_b = st.columns(2)
    with col_a:
        origin = st.selectbox("Select origin", all_places, index=0)
    with col_b:
        destination = st.selectbox("Select destination", all_places, index=min(1, len(all_places)-1))

# Unsafe zone reporting form
    st.markdown("#### Report / Mark Unsafe Zone")
    ucol1, ucol2, ucol3 = st.columns(3)
    with ucol1:
        unsafe_place = st.selectbox("Select place to mark unsafe (or choose 'Custom coords')",
                                    ["-- choose --"] + all_places + ["Custom coords"])
    with ucol2:
        unsafe_lat = st.text_input("Latitude (leave to use place coord)", key="unsafe_lat")
        unsafe_lon = st.text_input("Longitude (leave to use place coord)", key="unsafe_lon")
    with ucol3:
        unsafe_reason = st.text_input("Reason (short)", key="unsafe_reason")
        unsafe_radius = st.number_input("Radius (meters)", min_value=20, max_value=1000, value=150)
    if st.button("Submit unsafe zone"):
        if unsafe_place != "-- choose --" and unsafe_place != "Custom coords":
            coords = get_coords(unsafe_place)
            if coords:
                add_unsafe_zone(unsafe_place, coords[0], coords[1], unsafe_radius, unsafe_reason or "Reported")
                add_comment(unsafe_place, coords[0], coords[1], unsafe_reason or "Reported")
                st.success(f"Marked '{unsafe_place}' unsafe.")
            else:
                st.error("Selected place has no coordinates.")
        else:
            # require lat/lon
            if unsafe_lat and unsafe_lon:
                try:
                    add_unsafe_zone("Custom unsafe", float(unsafe_lat), float(unsafe_lon), unsafe_radius, unsafe_reason or "Reported")
                    add_comment("Custom unsafe", float(unsafe_lat), float(unsafe_lon), unsafe_reason or "Reported")
                    st.success("Marked custom coordinates as unsafe.")
                except Exception as e:
                    st.error("Invalid lat/lon: " + str(e))
            else:
                st.error("Please provide coordinates for custom unsafe zone.")

# Build graph and compute routes
    graph = build_graph()
    routes = []
    if origin and destination and origin != destination:
        routes = simple_k_routes(graph, origin, destination, K=3)

    # Assemble map layers
    # Points layer (places)
    df_points = pd.DataFrame(
        [
            {
                "lat": (CITY_COORDS.get(p) or st.session_state["custom_places"].get(p))[0],
                "lon": (CITY_COORDS.get(p) or st.session_state["custom_places"].get(p))[1],
                "place": p
            }
            for p in all_places if (CITY_COORDS.get(p) or st.session_state["custom_places"].get(p))
        ]
    )
    
# Unsafe zones layer
    uf = []
    for z in st.session_state["unsafe_zones"]:
        uf.append({"lat": z["lat"], "lon": z["lon"], "name": z["name"], "radius": z.get("radius_m", 150), "reason": z.get("reason", "")})
    df_unsafe = pd.DataFrame(uf) if uf else pd.DataFrame(columns=["lat", "lon", "name", "radius", "reason"])

    # Route lines
    line_data = []
    traffic_level_now = current_traffic_level_numeric()
    for idx, (path, dist) in enumerate(routes):
        coords = []
        for n in path:
            c = get_coords(n)
            if c:
                coords.append([c[0], c[1]])  # lat, lon
        if not coords:
            continue
        # simple per-route traffic: combine system traffic + (idx multiplier)
        avg_traffic = min(1.0, traffic_level_now + 0.1 * idx)
        color = traffic_to_rgb(avg_traffic)
        width = max(2, 8 - idx*2)
        # pydeck LineLayer expects list of [lon, lat] pairs when using get_path as a list; but it also works with lat lon depending on get_path accessor
        line_data.append({
            "path": [[p[0], p[1]] for p in coords],  # [lat, lon] for consistent order below
            "name": f"Route {idx+1}",
            "distance": dist,
            "traffic": avg_traffic,
            "color": color,
            "width": width,
            "nodes": " → ".join(path)
        })

# Build pydeck layers
    marker_layer = pdk.Layer(
        "ScatterplotLayer",
        data=df_points,
        get_position="[lon, lat]",
        get_radius=120,
        pickable=True,
        get_fill_color=[0, 0, 180],
        tooltip=True
    )

    # unsafe markers (red) - bigger
    unsafe_layer = pdk.Layer(
        "ScatterplotLayer",
        data=df_unsafe,
        get_position="[lon, lat]",
        get_radius="radius",
        pickable=True,
        get_fill_color=[200, 30, 30],
    )
    
# Draw circles for unsafe zones using IconLayer isn't necessary; instead we add another layer for polygons or use Scatterplot radius
    # Lines
    line_layer = None
    if line_data:
        line_layer = pdk.Layer(
            "LineLayer",
            data=line_data,
            get_path="path",
            get_width="width",
            get_color="color",
            pickable=True,
            rounded=True,
            auto_highlight=True
        )

# Center view between origin & destination (fallback to City Center)
    if origin in all_places and destination in all_places:
        ocoords = get_coords(origin)
        dcoords = get_coords(destination)
        if ocoords and dcoords:
            center_lat = (ocoords[0] + dcoords[0]) / 2
            center_lon = (ocoords[1] + dcoords[1]) / 2
        else:
            center_lat, center_lon = 26.72, 88.40
    else:
        center_lat, center_lon = 26.72, 88.40

    layers = [marker_layer, unsafe_layer]
    if line_layer:
        layers = [line_layer] + layers

    deck = pdk.Deck(
        layers=layers,
        initial_view_state=pdk.ViewState(latitude=center_lat, longitude=center_lon, zoom=12, pitch=45),
        tooltip={"text": "{name}\nReason: {reason}"}  # applies where fields exist
    )
    
    st.pydeck_chart(deck, use_container_width=True)

    # Show route summaries below map
    if routes:
        st.markdown("### Route Summaries")
        for idx, (path, dist) in enumerate(routes):
            km = dist if dist is not None else 0
            st.markdown(f"Route {idx+1} — cost: {km:.1f}  |  Path: {' → '.join(path)}")
    else:
        st.info("No routes to show. Choose different origin/destination or add more roads.")

    # Show unsafe zones and comments
    st.markdown("---")
    st.markdown("### Reported Unsafe Zones")
    for z in st.session_state["unsafe_zones"]:
        st.write(f"• {z['name']} — {z['reason']} (lat: {z['lat']:.6f}, lon: {z['lon']:.6f}, radius {z.get('radius_m',150)} m)")

    st.markdown("### User comments about unsafe zones")
    if st.session_state["comments"]:
        for c in st.session_state["comments"][::-1]:
            st.write(f"• [{c['ts'][:19]}] {c['place']} by {c['user']}: {c['reason']}")
    else:
        st.write("No comments yet. Be the first to report a concern!")

    # ========== Dashboard ==========
elif mode == "Official Dashboard":
    st.subheader("City Operations Dashboard")
    st.write("Future live analytics for Smart City administration.")
    st.write("Unsafe zones count:", len(st.session_state["unsafe_zones"]))
    st.write("User reports:", len(st.session_state["comments"]))
        
# ==========================================
#      INTEGRATED FEMALE SAFETY MODE
# ==========================================
elif mode == "Female Safety Mode":
    st.subheader("Female Safety — Route Evaluation & Live Tracking")

    left, right = st.columns([2, 1])

    with left:
        st.markdown("#### Plan Safer Route")
        c1, c2 = st.columns(2)
        with c1:
            start_lat = st.number_input("Start Lat", value=26.7185, format="%.6f")
            start_lon = st.number_input("Start Lon", value=88.4160, format="%.6f")
        with c2:
            end_lat = st.number_input("End Lat", value=26.7275, format="%.6f")
            end_lon = st.number_input("End Lon", value=88.4220, format="%.6f")
        
        if st.button("Evaluate Safety"):
            route = interpolate_route((start_lat, start_lon), (end_lat, end_lon), steps=15)
            seg_scores = per_segment_scores(route)
            avg_score = compute_safety_score(route)
            
            st.metric("Safety Score", f"{avg_score:.2f} / 1.0")
            
            # Draw Folium Map
            center = [(start_lat + end_lat) / 2, (start_lon + end_lon) / 2]
            m = folium.Map(location=center, zoom_start=15)
            
            # Draw Danger Zones
            
# ========== Next ==========
else:
    st.subheader("Future Scope")
    st.write("Voice control, IoT parking, and real traffic signals integration planned.")

st.markdown("---")
st.caption("SmartTravel - City | PM SHRI KV AFS Bagdogra")