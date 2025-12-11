# smart_travel_app.py

import streamlit as st
from streamlit_folium import st_folium
import folium
import time
import uuid
from geopy.distance import geodesic
from shapely.geometry import LineString, Point

# Import helpers and demo data from safety_module
from safety_module import (
    DANGER_ZONES,
    POLICE_STATIONS,
    CRIME_POINTS,
    STREET_LIGHTS,
    compute_safety_score,
    point_in_danger_zones,
    color_for_score,
)

st.set_page_config(layout="wide", page_title="SmartTravel — Safety Demo")

# ---------- Utility helpers (demo) ----------
def interpolate_route(start, end, steps=20):
    (s_lat, s_lon), (e_lat, e_lon) = start, end
    return [
        (s_lat + (e_lat - s_lat) * i / steps, s_lon + (e_lon - s_lon) * i / steps)
        for i in range(steps + 1)
    ]

def per_segment_scores(route_coords, window=3):
    """Compute a safety score per segment by evaluating small windows centered on each segment."""
    seg_scores = []
    n = len(route_coords)
    for i in range(n - 1):
        # take window of points around the segment midpoint
        mid_idx = i
        window_coords = []
        for j in range(max(0, mid_idx - window), min(n, mid_idx + window + 1)):
            window_coords.append(route_coords[j])
        score = compute_safety_score(window_coords)
        seg_scores.append(score)
    return seg_scores

def point_in_any_danger(lat, lon):
    hits = point_in_danger_zones(lat, lon)
    return hits

def distance_point_to_linestring_m(pt_lat, pt_lon, route_coords):
    line = LineString([(lon, lat) for lat, lon in route_coords])
    p = Point(pt_lon, pt_lat)
    nearest = line.interpolate(line.project(p))
    nearest_lat, nearest_lon = nearest.y, nearest.x
    return geodesic((pt_lat, pt_lon), (nearest_lat, nearest_lon)).meters

# ---------- UI ----------
st.title("SmartTravel — Female Safety (demo)")

left, right = st.columns([2, 1])

with left:
    st.header("Route planning & evaluation")
    c1, c2 = st.columns(2)
    with c1:
        start_lat = st.number_input("Start latitude", value=26.7185, format="%.6f")
        start_lon = st.number_input("Start longitude", value=88.4160, format="%.6f")
    with c2:
        end_lat = st.number_input("End latitude", value=26.7275, format="%.6f")
        end_lon = st.number_input("End longitude", value=88.4220, format="%.6f")
    steps = st.slider("Route granularity (steps)", 6, 40, 12)
    if st.button("Evaluate route safety"):
        route = interpolate_route((start_lat, start_lon), (end_lat, end_lon), steps=steps)
        seg_scores = per_segment_scores(route)
        avg_score = compute_safety_score(route)
        st.metric("Route safety score", f"{avg_score:.2f}")

        # Geofence check (route passing through danger zone)
        hits = []
        for (lat, lon) in route:
            dzs = point_in_any_danger(lat, lon)
            if dzs:
                for dz in dzs:
                    if dz['id'] not in [h['id'] for h in hits]:
                        hits.append(dz)
        if hits:
            st.warning(f"Route passes through {len(hits)} danger zone(s): " + ", ".join([h['name'] for h in hits]))
            st.info("Popup suggestion: 'This area has reported incidents. Choose a safer route?'")

        # Build folium map with colored segments
        center = [(start_lat + end_lat) / 2, (start_lon + end_lon) / 2]
        m = folium.Map(location=center, zoom_start=15)
        # add danger zones
        for dz in DANGER_ZONES:
            folium.Polygon(locations=dz['polygon'],
                           color='red', fill=True, fill_opacity=0.18, popup=dz['name']).add_to(m)
        # add police / lights / heat
        for p in POLICE_STATIONS:
            folium.Marker(location=[p[0], p[1]], popup='Police Station', icon=folium.Icon(color='blue', icon='shield')).add_to(m)
        for s in STREET_LIGHTS:
            folium.CircleMarker(location=[s[0], s[1]], radius=4, popup=f"light:{s[2]}", fill=True).add_to(m)

        # draw per-segment colored polyline
        for i in range(len(route) - 1):
            seg = [route[i], route[i + 1]]
            score = seg_scores[i]
            col = color_for_score(score)
            folium.PolyLine(locations=seg, color=col, weight=6, opacity=0.8).add_to(m)
        # draw start/end
        folium.Marker(location=route[0], popup="Start", icon=folium.Icon(color='green', icon='play')).add_to(m)
        folium.Marker(location=route[-1], popup="End", icon=folium.Icon(color='red', icon='stop')).add_to(m)
        st_folium(m, width=900, height=520)

with right:
    st.header("Live tracking (simulated)")
    st.markdown("This demo simulates a user moving along the chosen route. Use the token below to *share* tracking (demo — no backend).")
    share_token = st.text_input("Share token (paste or generate)", value="")
    if st.button("Generate share token"):
        share_token = str(uuid.uuid4())[:8]
        st.success(f"Share token: {share_token}")
        st.info("Share this token with family; they can paste it here to view simulated live location.")
    # pick route for simulation (use values currently in inputs)
    sim_steps = st.slider("Simulation steps", 5, 60, 20)
    sim_route = interpolate_route((start_lat, start_lon), (end_lat, end_lon), steps=sim_steps)

    # simulation controls
    sim_col1, sim_col2 = st.columns(2)
    with sim_col1:
        start_sim = st.button("Start tracking (simulate)")
    with sim_col2:
        stop_sim = st.button("Stop simulation")
    # persistent session state for simulation
    if 'sim_index' not in st.session_state:
        st.session_state.sim_index = 0
        st.session_state.sim_running = False
        st.session_state.last_move_time = time.time()
        st.session_state.was_paused = False

    if start_sim:
        st.session_state.sim_running = True
        st.session_state.was_paused = False

    if stop_sim:
        st.session_state.sim_running = False
        st.session_state.was_paused = True

    # Simulate movement by advancing the index each rerun (demo)
    if st.session_state.sim_running:
        # advance index (wrap at end)
        st.session_state.sim_index = min(st.session_state.sim_index + 1, len(sim_route) - 1)
        st.session_state.last_move_time = time.time()
        # small sleep to make simulation noticeable (Streamlit reruns)
        time.sleep(0.6)
        st.experimental_rerun()

    current_pos = sim_route[st.session_state.sim_index]
    st.write("Current simulated position:", (round(current_pos[0], 6), round(current_pos[1], 6)))

    # Display map with current position and route
    center_live = current_pos
    m2 = folium.Map(location=center_live, zoom_start=16)
    folium.PolyLine(locations=sim_route, color='gray', weight=4, opacity=0.6).add_to(m2)
    folium.Marker(location=current_pos, popup="You (simulated)", icon=folium.Icon(color='purple', icon='user')).add_to(m2)
    # add danger zones
    for dz in DANGER_ZONES:
        folium.Polygon(locations=dz['polygon'], color='red', fill=True, fill_opacity=0.18, popup=dz['name']).add_to(m2)
    st_folium(m2, width=420, height=360)

    # Danger-zone geofence alert for live point
    dz_hits = point_in_any_danger(current_pos[0], current_pos[1])
    if dz_hits:
        st.error("ALERT: You are inside a reported danger zone: " + ", ".join([h['name'] for h in dz_hits]))
        st.info("Popup: 'Alert: This area has reported incidents. Choose a safer route?'")

    # Idle alert (if stopped for > idle_threshold AND inside unsafe area)
    idle_threshold_sec = 10 * 60  # demo uses 10 minutes in production; here keep configurable
    idle_demo_threshold = st.number_input("Idle alert threshold (seconds, demo)", value=30, step=10)
    # detect idleness for demo (if simulation paused or index hasn't changed)
    if st.session_state.was_paused or (time.time() - st.session_state.last_move_time) > idle_demo_threshold:
        # check area safety where user is idle
        nearby_score = compute_safety_score([current_pos])
        if nearby_score < 0.5:
            st.warning("Idle alert: You've been stationary in a low-safety area. Notify trusted contacts?")
            if st.button("Send idle alert (demo)"):
                st.success("Idle alert (demo): trusted contacts notified.")

    # Route deviation warning
    deviation_meters = distance_point_to_linestring_m(current_pos[0], current_pos[1], sim_route)
    deviation_threshold = st.number_input("Route deviation threshold (meters)", value=50)
    if deviation_meters > deviation_threshold:
        st.warning(f"Route deviation: You are {int(deviation_meters)} m away from planned route. Consider recalculating route or returning to route.")

    # Share link (demo only: we just show a URL-like string)
    if share_token:
        fake_link = f"https://smarttravel.demo/track?token={share_token}"
        st.text_input("Demo share link (copy & send):", value=fake_link)

st.markdown("---")
st.caption("Demo note: This app uses simulated data and client-side simulation only. For a real product you must: (1) store and broadcast live location securely to an authenticated backend, (2) implement consent & privacy controls, (3) rate-limit SOS/alerts, and (4) secure share links with authentication and expiration.")
