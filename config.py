# ---- What to track ----------------------------------------------------------
CINEMA = "Pokhara"
SITE_URL = "https://www.qfxcinemas.com/"
TZ = "Asia/Kathmandu"          # all showtimes are Nepal time, wherever this runs (PC, GitHub...)

# ---- Schedule ---------------------------------------------------------------
START_BEFORE_MIN = 120    # start capturing a show this many minutes before it begins
INTERVAL_MIN = 10         # ...then every N minutes
AFTER_START_MIN = 15      # ...and keep going this long after it begins
DISCOVER_EVERY_MIN = 180  # re-read movies + showtimes from the site every N minutes
DISCOVER_DAYS = 2         # how many days ahead to look (today + tomorrow)

# ---- Browser ----------------------------------------------------------------
HEADLESS = True           # invisible. Use `python worker.py --once --show` to watch it
VIEWPORT = {"width": 1920, "height": 1080}
PAGE_ZOOM = 1.0           # if the capture still looks too big try 0.8
CROP_TO_SEATMAP = True
KEEP_SHOTS = True         # Keep original + annotated screenshots for audit/debugging

# ---- Folders (docs/ is what GitHub Pages publishes) -----------------------------
DATA_DIR = "docs/data"
POSTER_DIR = "docs/posters"
SHOT_DIR = "shots"
