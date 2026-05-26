# safety_module.py
from shapely.geometry import Point, Polygon
from geopy.distance import geodesic

# --- Bagdogra / Siliguri area mock data ---

DANGER_ZONES = [
    {
        "id": 1,
        "name": "Dark Alley near Market",
        "polygon": [[26.719, 88.417], [26.719, 88.419], [26.717, 88.419], [26.717, 88.417]],
    },
    {
        "id": 2,
        "name": "Isolated Industrial Area",
        "polygon": [[26.724, 88.420], [26.726, 88.421], [26.725, 88.423], [26.723, 88.422]],
    },
    {
        "id": 3,
        "name": "Abandoned Warehouse Zone",
        "polygon": [[26.715, 88.410], [26.715, 88.412], [26.713, 88.412], [26.713, 88.410]],
    },
]

POLICE_STATIONS = [
    [26.722, 88.418],   # Station A — Central
    [26.715, 88.415],   # Station B — South
    [26.730, 88.395],   # Station C — West
]

STREET_LIGHTS = [
    [26.720, 88.416, "LED"],
    [26.721, 88.417, "Sodium"],
    [26.722, 88.419, "LED"],
    [26.725, 88.421, "Weak"],
    [26.718, 88.413, "LED"],
    [26.728, 88.400, "Sodium"],
    [26.726, 88.402, "LED"],
]

CRIME_POINTS = [
    [26.718, 88.418],
    [26.725, 88.422],
    [26.714, 88.411],
]


def point_in_danger_zones(lat, lon):
    """Return list of danger zone dicts that contain the given point."""
    p = Point(lon, lat)  # Shapely uses (x=lon, y=lat)
    return [
        dz for dz in DANGER_ZONES
        if Polygon([(pt[1], pt[0]) for pt in dz["polygon"]]).contains(p)
    ]


def compute_safety_score(coords_list):
    """
    Score 0.0 (dangerous) – 1.0 (safe) averaged over all points.
    Penalties: inside danger zone (−0.4), near crime (−0.2).
    Bonuses:   near police (+ 0.15), near good street light (+0.05).
    """
    if not coords_list:
        return 0.5

    scores = []
    for lat, lon in coords_list:
        s = 0.8

        if point_in_danger_zones(lat, lon):
            s -= 0.4

        for cp in CRIME_POINTS:
            if geodesic((lat, lon), (cp[0], cp[1])).meters < 300:
                s -= 0.2
                break

        for ps in POLICE_STATIONS:
            if geodesic((lat, lon), (ps[0], ps[1])).meters < 600:
                s += 0.15
                break

        for sl in STREET_LIGHTS:
            if geodesic((lat, lon), (sl[0], sl[1])).meters < 150 and sl[2] in ("LED", "Sodium"):
                s += 0.05
                break

        scores.append(max(0.0, min(1.0, s)))

    return round(sum(scores) / len(scores), 3)


def color_for_score(score):
    if score > 0.65:
        return "green"
    if score > 0.40:
        return "orange"
    return "red"


def nearest_police_station(lat, lon):
    """Return (station_coords, distance_meters) for the nearest police station."""
    best, best_dist = None, float("inf")
    for ps in POLICE_STATIONS:
        d = geodesic((lat, lon), (ps[0], ps[1])).meters
        if d < best_dist:
            best_dist, best = d, ps
    return best, best_dist


def get_route_safety_details(coords_list):
    """Return a dict with danger zones hit, crime proximity flag, nearest police."""
    details = {
        "passes_danger_zones": [],
        "crime_proximity": False,
        "nearest_police": None,
        "nearest_police_dist": None,
    }
    seen_ids = set()
    for lat, lon in coords_list:
        for dz in point_in_danger_zones(lat, lon):
            if dz["id"] not in seen_ids:
                details["passes_danger_zones"].append(dz)
                seen_ids.add(dz["id"])
        if not details["crime_proximity"]:
            for cp in CRIME_POINTS:
                if geodesic((lat, lon), (cp[0], cp[1])).meters < 300:
                    details["crime_proximity"] = True
                    break

    if coords_list:
        mid = coords_list[len(coords_list) // 2]
        ps, dist = nearest_police_station(mid[0], mid[1])
        details["nearest_police"] = ps
        details["nearest_police_dist"] = dist

    return details
