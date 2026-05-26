# theme_manager.py
import datetime


def get_season_label() -> str:
    month = datetime.datetime.now().month
    hour  = datetime.datetime.now().hour
    is_night = hour >= 20 or hour < 6

    if month in (12, 1, 2):   season = "Winter"
    elif month in (3, 4):     season = "Spring"
    elif month in (5, 6):     season = "Summer"
    elif month in (7, 8, 9):  season = "Monsoon"
    else:                     season = "Autumn"

    suffix = "🌙 Night" if is_night else "☀️ Day"
    return f"{season} · {suffix}"


# Kept for backwards-compat — returns (empty_css, label)
def set_dynamic_background():
    return "", get_season_label()
