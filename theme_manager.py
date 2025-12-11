# theme_manager.py
import datetime

def get_season_info():
    """
    Returns the current season and a background image URL based on the month.
    """
    month = datetime.datetime.now().month

    # Map months to seasons (India/General Northern Hemisphere context)
    if month in [12, 1, 2]:
        season = "Winter"
        # Winter: Snowy mountains or cozy vibes
        img_url = "https://images.unsplash.com/photo-1491002052546-bf38f186af56?q=80&w=2000&auto=format&fit=crop"
    elif month in [3, 4]:
        season = "Spring"
        # Spring: Flowers and greenery
        img_url = "https://images.unsplash.com/photo-1490750967868-58cb75063ed4?q=80&w=2000&auto=format&fit=crop"
    elif month in [5, 6]:
        season = "Summer"
        # Summer: Bright sun, clear sky
        img_url = "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?q=80&w=2000&auto=format&fit=crop"
    elif month in [7, 8, 9]:
        season = "Monsoon"
        # Monsoon: Rain, clouds
        img_url = "https://images.unsplash.com/photo-1515694346937-94d85e41e6f0?q=80&w=2000&auto=format&fit=crop"
    else: # 10, 11
        season = "Autumn"
        # Autumn: Orange leaves
        img_url = "https://images.unsplash.com/photo-1507371341162-63b5acf22f2e?q=80&w=2000&auto=format&fit=crop"

    return season, img_url

def set_dynamic_background():
    """
    Generates the CSS to set the background image with 50% transparency overlay.
    """
    season, url = get_season_info()

    # We use a linear-gradient overlay to achieve the "50% transparency" effect
    # This places a semi-transparent white layer ON TOP of the image so text remains readable.
    css = f"""
    <style>
    .stApp {{
        background-image: linear-gradient(rgba(255, 255, 255, 0.3), rgba(255, 255, 255, 0.3)), url("{url}");
        background-attachment: fixed;
        background-size: cover;
    }}
    /* Optional: Make the header text pop a bit more against the background */
    h1, h2, h3, h4 {{
        text-shadow: 1px 1px 2px rgba(255,255,255,0.8);
    }}
    </style>
    """
    return css, season