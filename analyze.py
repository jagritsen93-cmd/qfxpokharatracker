"""Count seats by status from a screenshot of the QFX seat map, split by price tier.

Seat icons are outlined in a status colour. We threshold by hue, join each icon's
outline into one blob, keep only blobs shaped like a seat, and assign each to the
price tier (band of rows under a "PLATINUM NPR 250.00"-style header) it sits in.
"""
import cv2
import numpy as np

# HSV ranges (OpenCV: H 0-179), calibrated on QFX's dark seat-map theme.
RANGES = {
    "available": [((75, 120, 100), (100, 255, 255))],                    # teal
    "reserved":  [((101, 120, 100), (125, 255, 255))],                   # blue
    "sold":      [((0, 120, 100), (10, 255, 255)),
                  ((170, 120, 100), (179, 255, 255))],                   # red
    "picked":    [((18, 120, 120), (35, 255, 255))],                     # yellow
}
COLOURS = {"available": (200, 200, 0), "reserved": (255, 120, 0),
           "sold": (0, 0, 255), "picked": (0, 255, 255)}   # BGR, for the debug image


def _blobs(hsv, ranges, s=1.0):
    """Seat-shaped blobs for one status: list of (x, y, w, h)."""
    k = max(3, int(round(5 * s)) | 1)
    mask = np.zeros(hsv.shape[:2], np.uint8)
    for lo, hi in ranges:
        mask |= cv2.inRange(hsv, np.array(lo), np.array(hi))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))  # join outline
    _, _, stats, _ = cv2.connectedComponentsWithStats(mask)
    out = []
    for x, y, w, h, area in stats[1:]:
        # seat icons: small, roughly 1.0-1.7x wider than tall, reasonably filled.
        # (text is long & thin, the screen curve is long & flat, logos are tall)
        if 8 * s <= w <= 40 * s and 7 * s <= h <= 30 * s and 1.0 <= w / h <= 1.7 and area >= 50 * s * s:
            out.append((int(x), int(y), int(w), int(h)))
    return out


def count_tiers(image_path, tiers, x_range=None, debug_path=None, scale=1.0):
    """tiers: [{"name": "PLATINUM", "price": 250, "y0": 215, "y1": 595}, ...]  (image pixels)
    x_range: (x0, x1) of the seat grid, to ignore the poster / menus on the sides.
    Returns {"tiers": [...per-tier counts...], "sold": n, ..., "revenue": NPR}.
    """
    img = cv2.imread(image_path)
    if img is None:
        raise RuntimeError(f"Could not read screenshot: {image_path}")
    H, W = img.shape[:2]
    x0, x1 = x_range or (0, W)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

    result = {"tiers": []}
    found = {s: _blobs(hsv, r, scale) for s, r in RANGES.items()}
    result["detected_blobs"] = {status: len(boxes) for status, boxes in found.items()}
    for t in tiers:
        row = {"name": t["name"], "price": t["price"],
               **{s: 0 for s in RANGES}}
        for status, boxes in found.items():
            for (x, y, w, h) in boxes:
                cy = y + h / 2
                if t["y0"] <= cy < t["y1"] and x0 <= x + w / 2 <= x1:
                    row[status] += 1
                    if debug_path:
                        cv2.rectangle(img, (x - 2, y - 2), (x + w + 2, y + h + 2), COLOURS[status], 1)
        row["total"] = sum(row[s] for s in RANGES)
        row["revenue"] = row["sold"] * t["price"]
        result["tiers"].append(row)

    for row in result["tiers"]:
        row["reserved"] += row.pop("picked")      # yellow = someone is mid-checkout
    for k in ["available", "reserved", "sold", "total", "revenue"]:
        result[k] = sum(r[k] for r in result["tiers"])

    # These checks identify obviously incomplete captures; they do not claim to
    # detect every uncoloured/unknown seat in the screenshot.
    warnings = []
    if result["total"] == 0:
        warnings.append("no_seats_detected")
    if not result["tiers"]:
        warnings.append("no_price_tiers_detected")
    if any(t["total"] == 0 for t in result["tiers"]):
        warnings.append("empty_price_tier")
    result["quality"] = {
        "status": "warning" if warnings else "unverified",
        "warnings": warnings,
        "detected_blobs": result["detected_blobs"],
        "tier_count": len(result["tiers"]),
    }
    if debug_path:
        for t in tiers:
            cv2.line(img, (int(x0), int(t["y0"])), (int(x1), int(t["y0"])), (255, 0, 255), 1)
        cv2.imwrite(debug_path, img)
    return result
