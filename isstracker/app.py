import curses 
import json
import time
import urllib.request
from collections import deque
import os
import re 

URL = "https://api.wheretheiss.at/v1/satellites/25544"

MAP_FILE =os.path.join(os.path.dirname(os.path.abspath(__file__)), "map.txt")

def load_map(path):
    with open(path, encoding="utf-8-sig") as f:
        rows= f.read().expandtabs().rstrip().split("\n")
    width =max(len(row) for row in rows)
    if width== 0:
        raise ValueError(f"{path} is empty")
    return [row.ljust(width) for row in rows]

MAP =load_map(MAP_FILE)


def fetch():
    with urllib.request.urlopen(URL,timeout=5) as r:
        return json.load(r)

def is_land(lat, lon):
    row = min(int((90 - lat) / 180 * len(MAP)), len(MAP) - 1)
    col = min(int((lon + 180) / 360 * len(MAP[0])), len(MAP[0]) - 1)
    return MAP[row][col] not in " .~"

def to_screen(lat, lon, width, height):
    x =int((lon + 180) / 360 * (width - 1))
    y =int((90 - lat) / 180 * (height - 1))
    return y, x

def setup_colours():
    curses.start_color()
    curses.init_pair(1, curses.COLOR_BLACK, curses.COLOR_GREEN) # land
    curses.init_pair(2, curses.COLOR_CYAN, curses.COLOR_BLUE)       # ocean
    curses.init_pair(3, curses.COLOR_YELLOW, curses.COLOR_BLACK)  # trail
    curses.init_pair(4, curses.COLOR_WHITE, curses.COLOR_RED)   # ISS

def draw_map(screen, width, height):
    for y in range(height):
        for x in range(width):
            lat = 90 -y / (height-1)* 180
            lon = x /(width - 1) * 360 - 180
            if is_land(lat, lon):
                screen.addstr(y, x, ".", curses.color_pair(1))
            else:
                screen.addstr(y,x, " ", curses.color_pair(2))

CREW_URL = "https://corquaid.github.io/international-space-station-APIs/JSON/people-in-space.json"

def fetch_crew():
    with urllib.request.urlopen(CREW_URL,timeout=5) as r:
        people = json.load(r)["people"]
    return [(p["name"], p["country"]) for p in people if p["iss"]]

def draw_crew(screen, crew,width, height):
    if crew is None:
        lines = ["Could not load crew. Press c twice to retry."]
    else:
        lines =[f"Astronauts on the ISS: {len(crew)}", ""]
        lines += [f"{name} - {country}" for name, country in crew]
    for y,line in enumerate(lines[:height]):
        screen.addnstr(y,0, line,width)

def fetch_history():
    now= int(time.time())
    times =",".join(str(now - s) for s in range(2160, 0, -240))
    with urllib.request.urlopen(f"{URL}/positions?timestamps={times}", timeout=5) as r:
        return [(p["latitude"], p["longitude"]) for p in json.load(r)]
def main(screen):
    try:
        curses.curs_set(0)
    except curses.error:
        pass
    setup_colours()
    screen.timeout(200)
    trail= deque(maxlen=300)
    data, last, status = None, 0, "Loading..."
    crew, show_crew = None, False
    try:
        trail.extend(fetch_history())
    except (OSError, ValueError, KeyError):
        pass  # the trail will still build up live

    while True:
        if time.time()- last >= 5:
            last =time.time()
            try:
                data =fetch()
                trail.append((data["latitude"], data["longitude"]))
                status = (f"Lat {data['latitude']:.2f}  Lon {data['longitude']:.2f}  "
                          f"Alt {data['altitude']:.0f} km  "
                          f"{data['velocity']:.0f} km/h  @: ISS  *: trail  c: crew  q: quit")
            except (OSError, ValueError):
                status = "No connection, retrying...  @: ISS  *: trail  c: crew  q: quit"

        screen.erase()
        rows, cols = screen.getmaxyx()
        if rows< 12 or cols < 40:
            screen.addstr(0, 0, "Enlarge window"[:cols - 1])
        else:
            width, height =cols -1, rows- 1
            if show_crew:
                draw_crew(screen,crew, width, height)
            else:
                draw_map(screen, width, height)
                for lat, lon in trail:
                    screen.addstr(*to_screen(lat, lon, width, height), "*",
                                  curses.color_pair(3) | curses.A_BOLD)
                if data:
                    pos = to_screen(data["latitude"], data["longitude"], width, height)
                    screen.addstr(*pos, "@", curses.color_pair(4) | curses.A_BOLD)
            screen.addnstr(rows -1, 0, status, cols - 1)
        screen.refresh()

        key = screen.getch()
        if key == ord("q"):
            break
        if key == ord("c"):
            show_crew =not show_crew
            if show_crew and crew is None:
                try:
                    crew= fetch_crew()
                except (OSError, ValueError, KeyError):
                    pass

def run():
    curses.wrapper(main)
if __name__ == "__main__":
    run()