# safety_module.py
import numpy as np
from shapely.geometry import Point, Polygon

# --- 1. MOCK DATA (The "Database") ---
# Bagdogra / Siliguri area mock data
DANGER_ZONES = [
    {
        "id": 1, 
        "name": "Dark Alley near Market", 
        "polygon": [[26.719, 88.417], [26.719, 88.419], [26.717, 88.419], [26.717, 88.417]]
    },
    {
        "id": 2, 
        "name": "Isolated Ind. Area", 
        "polygon": [[26.724, 88.420], [26.726, 88.421], [26.725, 88.423]]
    }
]

POLICE_STATIONS = [
    [26.722, 88.418], # Station A
    [26.715, 88.415]  # Station B
]

STREET_LIGHTS = [
    [26.720, 88.416, "LED"],
    [26.721, 88.417, "Sodium"],
    [26.722, 88.419, "LED"],
    [26.725, 88.421, "Weak"]
]

CRIME_POINTS = [
    [26.718, 88.418],
    [26.725, 88.422]
]

# --- 2. CALCULATION LOGIC ---

def point_in_danger_zones(lat, lon):
    """Returns a list of danger zones containing the point."""
    p = Point(lon, lat) # Shapely uses (x, y) = (lon, lat)
    hits = []
    for dz in DANGER_ZONES:
        # Create polygon from the coordinate list
        # Note: Input data is typically [lat, lon], shapely needs [lon, lat]
        poly_coords = [(pt[1], pt[0]) for pt in dz['polygon']]
        poly = Polygon(poly_coords)
        if poly.contains(p):
            hits.append(dz)
    return hits

def compute_safety_score(coords_list):
    """
    Dummy logic: 
    Start with score 1.0 (Safe).
    Subtract for being near crime points.
    Add for being near police/lights.
    """
    if not coords_list:
        return 0.5
    
    # Simple average based on proximity to "bad" things for the demo
    score = 0.8 # Base safe score
    
    # If the route passes through a danger zone, penalize heavily
    for (lat, lon) in coords_list:
        if point_in_danger_zones(lat, lon):
            score -= 0.3
            break # One hit is enough to lower score
            
    return max(0.1, min(1.0, score))

def color_for_score(score):
    if score > 0.7: return 'green'
    if score > 0.4: return 'orange'
    return 'red'