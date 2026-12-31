import json
import urllib.request

URL = "https://api.wheretheiss.at/v1/satellites/25544"

def fetch():
    with urllib.request.urlopen(URL, timeout=5) as r:
        return json.load(r)

if __name__ == "__main__":
    print(fetch())

    