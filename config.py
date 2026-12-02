# ---- What to track ----------------------------------------------------------
CINEMA = "Pokhara"
SITE_URL = "https://www.qfxcinemas.com/"
TZ = "Asia/Kathmandu"          # all showtimes are Nepal time, wherever this runs (PC, GitHub...)

# ---- Schedule ---------------------------------------------------------------
TRACKING_START_HOUR = 5   # begin daily tracking at 05:00 Nepal time
INTERVAL_MIN = 10         # capture each visible, not-yet-started show every N minutes
DISCOVER_EVERY_MIN = 10   # refresh movie + showtime listings every N minutes
DISCOVER_DAYS = 2         # discover today + tomorrow when QFX displays both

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
