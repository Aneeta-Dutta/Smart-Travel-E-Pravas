# SmartTravel — E-Pravas

Smart city navigation and community safety platform for Bagdogra / Siliguri, West Bengal.
Built by students of **PM SHRI Kendriya Vidyalaya AFS Bagdogra** as part of the Smart City Initiative.

---

## Setup

**Requirements:** Python 3.9 or higher.

```bash
# 1. Clone the repository
git clone https://github.com/yourusername/Smart-Travel-E-Pravas.git
cd Smart-Travel-E-Pravas

# 2. (Recommended) Create a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
streamlit run smart_travel_app.py
```

Open `http://localhost:8501` in your browser. The app runs entirely offline except for:
- Map tiles (CartoDB Voyager / ESRI Satellite — requires internet)
- Real driving routes (OSRM public API — requires internet)
- Place search / geocoding (Nominatim — requires internet)

No API keys are needed.

---

## Features

### Navigation
Search any origin and destination by place name, GPS coordinates, or device location. The app fetches a real driving route via the OSRM API and displays turn-by-turn directions with distance and traffic-adjusted ETA. Voice guidance (gTTS) reads out the route summary aloud and can be toggled off from the sidebar.

### City Map
Displays all 10 city landmarks on an interactive Folium map with the shortest path between any two locations computed by Dijkstra's algorithm over the local road graph. From this page you can also add custom locations by name and coordinates, and submit unsafe zone reports that persist for the session and appear on all maps.

### Safety Mode
Enter start and end GPS coordinates to get a safety analysis of that route. The route is interpolated into 20 segments and each segment is scored (0.0–1.0) based on:

| Factor | Score change |
|---|---|
| Inside a mapped danger zone polygon | −0.40 |
| Within 300 m of a crime incident | −0.20 |
| Within 600 m of a police station | +0.15 |
| Within 150 m of a working street light | +0.05 |
| Base score | 0.80 |

Score bands: **≥ 0.65** safe (green) · **0.40–0.65** moderate (orange) · **< 0.40** high risk (red).

Results include a segment bar chart, a colour-coded safety map with all overlays (danger zones, crime points, police stations, street lights), nearest police station distance, an SOS button, and time-aware safety tips.

### Community Safety
Crowd-sourced hazard reporting board. Anyone can mark a location as unsafe, describe what they experienced, and the community can vote or reply. Risk colour is computed live from all votes and thread replies:

- **Red (High Risk)** — more than 65% of votes say unsafe
- **Orange (Moderate Risk)** — between 35% and 65% unsafe votes
- **Yellow (Community Safe)** — fewer than 35% unsafe votes

All reports appear on a shared map with colour-coded pins. Reports added in a session are visible immediately.

### Dashboard
Overview of the city network: metric cards for locations, road connections, unsafe zones, and community reports. Includes a 24-hour traffic load chart with a live "now" marker, a road network graph showing all connections and their distances, and tables for unsafe zones and community reports.

---

## Project Structure

```
Smart-Travel-E-Pravas/
├── smart_travel_app.py   # Main application — all pages, UI, routing, maps
├── safety_module.py      # Safety scoring engine — danger zones, crime, police, lights
├── theme_manager.py      # Season and day/night label for the page header
├── requirements.txt      # Python dependencies
└── README.md
```

### safety_module.py
Contains all static safety data for the Bagdogra/Siliguri area (mock data for demonstration): danger zone polygons, police station coordinates, street light positions, and crime incident points. Edit the lists at the top of this file to update coverage for a real deployment.

### theme_manager.py
Returns a season and day/night label string used in the page header. Season is derived from the current month; night mode activates between 20:00 and 06:00.

---

## Dependencies

| Package | Purpose |
|---|---|
| `streamlit` | Web application framework |
| `streamlit-folium` | Embeds Folium maps inside Streamlit |
| `streamlit-option-menu` | Horizontal top navigation bar |
| `streamlit-js-eval` | Browser geolocation access |
| `folium` | Interactive 2D maps |
| `plotly` | Charts (bar, network graph) |
| `geopy` | Geodesic distance calculations and Nominatim geocoding |
| `shapely` | Polygon-based danger zone detection |
| `gTTS` | Text-to-speech voice guidance |
| `requests` | OSRM routing API calls |
| `pandas` / `numpy` | Data handling |
| `pydeck` | Included in requirements; not actively used in current version |

---

## City Coverage

10 locations in Bagdogra / Siliguri with 20 weighted road connections. Custom locations can be added per session from the City Map page.

| Location | Lat | Lon |
|---|---|---|
| City Center | 26.7280 | 88.4000 |
| Railway Station | 26.7200 | 88.4200 |
| Shopping Mall | 26.7320 | 88.4100 |
| IT Park | 26.7000 | 88.4300 |
| Airport | 26.6800 | 88.3300 |
| University | 26.7200 | 88.3900 |
| Bus Terminal | 26.7400 | 88.3800 |
| Hospital | 26.7260 | 88.4020 |
| Police Headquarters | 26.7240 | 88.4060 |
| Market Square | 26.7300 | 88.3980 |

---

## Notes

- All session data (custom locations, unsafe zone reports, community votes) is stored in Streamlit session state and resets on page refresh. There is no database.
- The OSRM routing API (`router.project-osrm.org`) is a free public service with no rate-limit guarantees. If it is unavailable, route fetch will fail silently.
- Voice guidance generates a temporary MP3 file on the server and plays it inline. It requires the server to have write access to the system temp directory.
- The safety data (danger zones, crime points, police stations) is mock data for demonstration purposes. Replace the lists in `safety_module.py` with real data for a production deployment.

---

## License

MIT — free for educational and non-commercial use.
