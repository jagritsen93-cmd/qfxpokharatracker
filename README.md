# Box Office Tracker (QFX Pokhara)

Finds movies + showtimes by itself, captures seat-map screenshots, estimates aggregate sold tickets and box office by show/movie, and publishes a dashboard.

**Important:** revenue is an estimate from screenshot-detected sold seats multiplied by the configured ticket prices in `pricing.py`. It is not an official QFX collection figure. Screenshot colour detection can miss seats, so the dashboard reports detected-seat occupancy and flags suspicious captures for review. It does not record individual bookings or select seats.

## Run it on your PC (24/7)
    pip install -r requirements.txt
    playwright install chromium
    python worker.py --discover --show     # test: does it find your movies and showtimes?
    python worker.py --loop --push         # run forever; --push publishes to GitHub after each update

If --discover finds nothing: `python worker.py --probe` and send me the `probe/` folder.

## Put the website on GitHub Pages
1. Create a **public** GitHub repo and upload this folder (or `git push` it).
2. Settings -> Pages -> Deploy from branch -> `main` and folder `/docs`.
3. Settings -> Actions -> General -> Workflow permissions -> **Read and write**.
4. Actions tab -> `tracker` -> Run workflow. After that it checks every 10 minutes. Tracking begins at 05:00 Nepal time. Every visible show for today and tomorrow is captured every 10 minutes until that show starts; the listing is also refreshed every 10 minutes. GitHub Actions can start a scheduled run a little late, so exact minute timing is not guaranteed.

Your site: `https://YOUR-NAME.github.io/REPO-NAME/`

Edit prices in `pricing.py`, timings in `config.py`.

Successful original and annotated screenshots are retained in the `shots/` folder during a run and uploaded as a GitHub Actions artifact for 14 days. Download the artifact from the workflow run when you need to audit a capture. Locally, screenshots remain in `shots/` until you remove them.

## View it on your PC (localhost)
    python serve.py            # website only -> http://localhost:8000
    python serve.py --track    # website + tracker running in the background
On Windows you can double-click `run_local.bat`. Don't run this at the same time as the GitHub Action, or the two will conflict on `docs/data`.
