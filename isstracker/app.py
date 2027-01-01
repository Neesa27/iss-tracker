import curses 
import json
import time
import urllib.request
from collections import deque

URL = "https://api.wheretheiss.at/v1/satellites/25544"

# (north, south, weast, east)

LAND = [
    (72, 50, -168, -60), (50, 30, -125, -70), (30, 15, -110, -85),
    (83, 62, -55, -20), (12, -20, -80, -35), (-20, -55, -73, -55),
    (35, 5, -17, 40), (5, -35, 10, 40), (70, 37, -10, 40),
    (75, 45, 40, 180), (45, 25, 35, 120), (25, 8, 70, 88),
    (25, 10, 95, 108), (-12, -38, 114, 153), (-70, -90, -180, 180),
]

def fetch():
    with urllib.request.urlopen(URL,timeout=5) as r:
        return json.load(r)

def is_land(lat, lon):
    return any(s <= lat <= n and w <= lon <= e for n, s, w, e in LAND)

def to_screen(lat, lon, width, height):
    x = int((lon + 180) / 360 * (width - 1))
    y = int((90 - lat) / 180 * (height - 1))
    return y, x

def draw_map(screen, width, height):
    for y in range(height):
        for x in range(width):
            lat = 90 - y / (height - 1) * 180
            lon = x /(width - 1) * 360 - 180
            if is_land(lat, lon):
                screen.addstr(y, x, ".")

def main(screen):
    try:
        curses.curs_set(0)
    except curses.error:
        pass
    screen.timeout(200)  # wait upto 0.2s for a keey
    trail= deque(maxlen=300)
    data, last, status = None, 0, "Loading..."

    while True:
        if time.time() - last >= 5:
            last = time.time()
            try:
                data = fetch()
                trail.append((data["latitude"], data["longitude"]))
                status = (f"Lat {data['latitude']:.2f}  Lon {data['longitude']:.2f}  "
                          f"Alt {data['altitude']:.0f} km  "
                          f"{data['velocity']:.0f} km/h  q: quit")
            except (OSError, ValueError):
                status = "No connection, retrying...  q: quit"

        screen.erase()
        rows, cols = screen.getmaxyx()
        if rows < 12 or cols < 40:
            screen.addstr(0, 0, "Enlarge window"[:cols - 1])
        else:
            width, height = cols - 1, rows - 1
            draw_map(screen, width, height)
            for lat, lon in trail:
                screen.addstr(*to_screen(lat, lon, width, height), "*")
            if data:
                pos= to_screen(data["latitude"], data["longitude"], width, height)
                screen.addstr(*pos, "@", curses.A_BOLD)
            screen.addnstr(rows - 1, 0, status, cols - 1)
        screen.refresh()

        if screen.getch() == ord("q"):
             break

def run():
    curses.wrapper(main)
if __name__ == "__main__":
    run()