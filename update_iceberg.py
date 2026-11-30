import json
import os
import time
import urllib.request

TIERS = [
    {"Name": "Mainstream Fangames {150k-∞ Visits}", "MinVisits": 150_000},
    {"Name": "Popular/Well-Known {40k-150k Visits}", "MinVisits": 40_000},
    {"Name": "Slightly Less Popular {20k-40k Visits}", "MinVisits": 20_000},
    {"Name": "Not That Known {5k-20k Visits}", "MinVisits": 5_000},
    {"Name": "Overlooked {2k-5k Visits}", "MinVisits": 2_000},
    {"Name": "Very Overlooked {1k-2k Visits}", "MinVisits": 1_000},
    {"Name": "Unpopular {300-1k Visits}", "MinVisits": 300},
    {"Name": "Obscure {100-300 Visits}", "MinVisits": 100},
    {"Name": "Unknown {0-100 Visits}", "MinVisits": 0},
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Accept": "application/json",
}

def format_visits(v):
    if v >= 1_000_000_000:
        return f"{int(v / 100_000_000) / 10:.1f}B"
    if v >= 1_000_000:
        return f"{int(v / 100_000) / 10:.1f}M"
    if v >= 1_000:
        return f"{int(v / 100) / 10:.1f}K"
    return str(v)

CACHE_FILE = "place_to_universe.json"

if os.path.exists(CACHE_FILE):
    with open(CACHE_FILE, "r", encoding="utf-8") as f:
        place_map = json.load(f)
else:
    place_map = {}

# Read ids.txt and auto-remove duplicate Place IDs
with open("ids.txt", "r", encoding="utf-8") as f:
    raw_ids = [line.strip() for line in f if line.strip().isdigit()]

place_ids = list(dict.fromkeys(raw_ids))

if len(place_ids) != len(raw_ids):
    with open("ids.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(place_ids) + "\n")

new_lookups = 0
for pid in place_ids:
    if pid not in place_map:
        url = f"https://roproxy.com{pid}/universe"
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                uid = json.loads(resp.read().decode()).get("universeId")
                if uid:
                    place_map[pid] = uid
                    new_lookups += 1
                    if new_lookups % 50 == 0:
                        with open(CACHE_FILE, "w", encoding="utf-8") as f:
                            json.dump(place_map, f)
        except Exception as e:
            print(f"Failed PlaceId {pid}: {e}")
        time.sleep(0.25)

with open(CACHE_FILE, "w", encoding="utf-8") as f:
    json.dump(place_map, f)

# Deduplicate Universe IDs so sub-places never appear twice
universe_ids = list(dict.fromkeys(str(place_map[pid]) for pid in place_ids if pid in place_map))

all_games = []
seen_universes = set()
for i in range(0, len(universe_ids), 100):
    batch = ",".join(universe_ids[i:i+100])
    url = f"https://roproxy.com{batch}"
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode()).get("data", [])
            for game in data:
                uid = game.get("id")
                if uid and uid not in seen_universes:
                    seen_universes.add(uid)
                    all_games.append(game)
    except Exception as e:
        print(f"Batch failed: {e}")
    time.sleep(0.5)

all_games.sort(key=lambda g: g.get("visits", 0), reverse=True)

organized = [{"Name": t["Name"], "MinVisits": t["MinVisits"], "Games": []} for t in TIERS]
for game in all_games:
    raw_name = game.get("name", "Unknown")
    visits = game.get("visits", 0)
    display_name = f"{raw_name} ({format_visits(visits)})"
    status = "privated" if game.get("privacyType") == "Private" else "public"

    for tier in organized:
        if visits >= tier["MinVisits"]:
            tier["Games"].append({
                "Name": display_name,
                "Visits": visits,
                "PlaceId": game.get("rootPlaceId"),
                "Status": status
            })
            break

with open("iceberg.json", "w", encoding="utf-8") as f:
    json.dump(organized, f, ensure_ascii=False)
