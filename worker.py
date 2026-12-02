"""The whole tracker in one script. Finds movies + showtimes by itself, captures the seat maps that are
due, stores everything in docs/data/*.json (which the website reads) and can publish to GitHub.

  python worker.py --once              one cycle (what GitHub Actions / a scheduler runs)
  python worker.py --loop --push       24/7 on your own PC: repeat every minute, publish after each change
  python worker.py --check             print work=true/false (is a browser needed right now?)
  python worker.py --discover          only read movies + showtimes (good first test)
  python worker.py --probe             save what the browser sees into probe/ (for debugging)
Add --show to watch the browser window.
"""
import argparse
import os
import subprocess
import time
from datetime import datetime, timedelta

import config
import datastore as ds
import pricing
from analyze import count_tiers


def log(msg):
    print(f"[{pricing.now():%H:%M:%S}] {msg}", flush=True)


# ------------------------------------------------------------------ what is due?
def tracking_active(now=None):
    """Tracking starts at the configured local Nepal-time hour each day."""
    now = now or pricing.now()
    return now.hour >= config.TRACKING_START_HOUR


def due_shows(now=None):
    """Capture every discovered show today/tomorrow every interval until its start."""
    now = now or pricing.now()
    if not tracking_active(now):
        return []

    out = []
    # QFX may expose tomorrow's listings before that day begins. Track them as
    # soon as visible, alongside every remaining show today.
    for d in (now, now + timedelta(days=1)):
        date = f"{d:%Y-%m-%d}"
        for s in ds.load_day(date)["shows"]:
            mins = (ds.show_start(s["date"], s["time"]) - now).total_seconds() / 60
            # A show is no longer tracked once its scheduled start time arrives.
            if mins <= 0:
                continue
            if s.get("fails", 0) >= 4:  # time listed but repeatedly fails to open
                continue
            if s["captures"]:
                age = (now - datetime.fromisoformat(s["captures"][-1]["at"])).total_seconds() / 60
                if age < config.INTERVAL_MIN:
                    continue
            out.append(s)
    return out

def need_discover(now=None, force=False):
    now = now or pricing.now()
    if force:
        return True
    if not tracking_active(now):
        return False

    sched = ds.load_schedule()
    age = lambda iso: (now - datetime.fromisoformat(iso)).total_seconds() / 60
    # If discovery failed, avoid retrying every minute in --loop mode.
    tried = sched.get("tried_at")
    if tried and age(tried) < 3:
        return False
    at = sched.get("discovered_at")
    return not at or age(at) >= config.DISCOVER_EVERY_MIN

# ------------------------------------------------------------------ one cycle
def run_discovery(sc):
    sched = ds.load_schedule()
    sched["tried_at"] = f"{pricing.now():%Y-%m-%dT%H:%M:%S}"
    ds.save_schedule(sched)
    res = sc.discover()
    sched = ds.load_schedule()
    for slug, m in res["movies"].items():
        cur = sched["movies"].get(slug, {"title": m["title"], "poster": ""})
        cur["title"] = m["title"]
        if m["poster_url"] and not (cur["poster"] and os.path.exists(os.path.join("docs", cur["poster"]))):
            ext = ".png" if ".png" in m["poster_url"].lower() else ".webp" if ".webp" in m["poster_url"].lower() else ".jpg"
            rel = f"posters/{slug}{ext}"
            if sc.download(m["poster_url"], os.path.join("docs", rel)):
                cur["poster"] = rel
                log(f'poster saved: {rel}')
        sched["movies"][slug] = cur
    for s in res["shows"]:
        ds.upsert_show(s["movie"], s["slug"], s["date"], s["time"])
    if res["shows"] or res["movies"]:                      # don't mark discovery done if the site gave us nothing
        sched["discovered_at"] = f"{pricing.now():%Y-%m-%dT%H:%M:%S}"
    ds.save_schedule(sched)
    return res


def run_capture(sc, show):
    os.makedirs(config.SHOT_DIR, exist_ok=True)
    path = os.path.join(config.SHOT_DIR, f'{show["key"]}_{pricing.now():%H%M%S}.png')
    label = f'{show["movie"]} {show["date"]} {show["time"]}'
    try:
        info = sc.capture(show, path)
        dbg = path.replace(".png", "_debug.png")
        r = count_tiers(path, info["tiers"], info["x_range"], debug_path=dbg, scale=info["scale"])
    except Exception as e:
        sc.failed_shot(path.replace(".png", "_FAILED.png"))
        ds.mark_fail(show["date"], show["key"], str(e).splitlines()[0])
        log(f"FAILED {label}: {str(e).splitlines()[0]}")
        return False
    now = pricing.now()
    by = {}
    tier_counts = []
    for t in r["tiers"]:
        name = t["name"].upper()
        a = by.setdefault(name, [0, 0])
        a[0] += t["sold"]
        a[1] += t["total"]
        tier_counts.append({"name": t["name"], "price": t["price"], "sold": t["sold"],
                            "available": t["available"], "reserved": t["reserved"],
                            "total": t["total"], "revenue": t["revenue"]})
    plat_price = next((t["price"] for t in r["tiers"] if t["name"].upper() == "PLATINUM"), 0)
    fmt = pricing.infer_fmt(show["date"], plat_price) if plat_price else ""
    mins = int((ds.show_start(show["date"], show["time"]) - now).total_seconds() // 60)

    # Compare against the previous screenshot for this same show. Large changes
    # are flagged for review rather than silently treated as verified sales.
    previous = show.get("captures", [])[-1] if show.get("captures") else None
    quality = dict(r.get("quality", {}))
    warnings = list(quality.get("warnings", []))
    if previous:
        if r["total"] != previous.get("total"):
            warnings.append("seat_total_changed")
        if r["sold"] < previous.get("sold", 0):
            warnings.append("sold_count_decreased")
        if r["sold"] - previous.get("sold", 0) > max(20, int(max(previous.get("total", 0), 1) * 0.25)):
            warnings.append("large_sold_count_jump")
    quality["warnings"] = sorted(set(warnings))
    quality["status"] = "warning" if warnings else "unverified"
    entry = {"at": f"{now:%Y-%m-%dT%H:%M:%S}", "min": mins, "sold": r["sold"], "available": r["available"],
             "reserved": r["reserved"], "total": r["total"], "revenue": r["revenue"],
             "tiers": tier_counts, "quality": quality,
             "plat": by.get("PLATINUM"), "sofa": by.get("SOFA")}
    ds.add_capture(show["date"], show["key"], entry, fmt)
    log(f'OK {label} {fmt}: sold {r["sold"]}/{r["total"]}  NPR {r["revenue"]:,.0f}')
    if config.KEEP_SHOTS:
        log(f"evidence saved: {path} and {dbg}")
    else:
        for f in (path, dbg):
            try:
                os.remove(f)
            except OSError:
                pass
    return True


def run_cycle(force_discover=False, headless=None):
    """Returns True if the browser was used."""
    from scraper import Scraper                            # imported late: --check must work without Playwright
    disc = need_discover(force=force_discover)
    if not disc and not due_shows():
        return False
    with Scraper(headless=headless, log=log) as sc:
        if disc:
            try:
                run_discovery(sc)
            except Exception as e:
                log(f"discovery failed: {str(e).splitlines()[0]}  (run: python worker.py --probe)")
        for show in due_shows():
            run_capture(sc, show)
    ds.write_index()
    return True


# ------------------------------------------------------------------ publishing
def push():
    def git(*a):
        return subprocess.run(["git", *a], capture_output=True, text=True)
    git("add", "docs")
    if git("diff", "--cached", "--quiet").returncode == 0:
        return
    git("commit", "-m", f"data {pricing.now():%Y-%m-%d %H:%M}")
    r = git("push")
    log("published" if r.returncode == 0 else f"push failed: {r.stderr.strip()[:200]}")


# ------------------------------------------------------------------ command line
def main():
    ap = argparse.ArgumentParser()
    for f in ("--once", "--loop", "--check", "--discover", "--probe", "--push", "--show"):
        ap.add_argument(f, action="store_true")
    a = ap.parse_args()
    headless = False if a.show else None

    if a.check:
        print("work=" + ("true" if need_discover() or due_shows() else "false"))
        return
    if a.probe or a.discover:
        from scraper import Scraper
        with Scraper(headless=headless, log=log) as sc:
            if a.probe:
                sc.probe()
            else:
                run_discovery(sc)
                ds.write_index()
        return
    if a.loop:
        log("tracking 24/7 - Ctrl+C to stop")
        while True:
            try:
                if run_cycle(headless=headless) and a.push:
                    push()
            except KeyboardInterrupt:
                raise
            except Exception as e:
                log(f"cycle error: {str(e).splitlines()[0]}")
            time.sleep(60)
    else:
        used = run_cycle(headless=headless)
        log("done" if used else "nothing due right now")
        if used and a.push:
            push()


if __name__ == "__main__":
    main()
