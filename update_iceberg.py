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

CACHE_FILE = "place_to_universe.json"

if os.path.exists(CACHE_FILE):
    with open(CACHE_FILE, "r") as f:
        place_map = json.load(f)
else:
    place_map = {}

with open("ids.txt", "r") as f:
    place_ids = [line.strip() for line in f if line.strip().isdigit()]

updated_cache = False
for pid in place_ids:
    if pid not in place_map:
        url = f"https://roblox.com{pid}/universe"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(req) as resp:
                uid = json.loads(resp.read().decode()).get("universeId")
                if uid:
                    place_map[pid] = uid
                    updated_cache = True
        except Exception as e:
            print(f"Failed PlaceId {pid}: {e}")
        time.sleep(0.15)

if updated_cache:
    with open(CACHE_FILE, "w") as f:
        json.dump(place_map, f)

universe_ids = list({str(place_map[pid]) for pid in place_ids if pid in place_map})

all_games = []
for i in range(0, len(universe_ids), 100):
    batch = ",".join(universe_ids[i:i+100])
    url = f"https://roblox.com{batch}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode()).get("data", [])
        all_games.extend(data)
    time.sleep(0.5)

all_games.sort(key=lambda g: g.get("visits", 0), reverse=True)

organized = [{"Name": t["Name"], "MinVisits": t["MinVisits"], "Games": []} for t in TIERS]
for game in all_games:
    visits = game.get("visits", 0)
    is_private = game.get("privacyType") == "Private"
    status = "privated" if is_private else "public"

    for tier in organized:
        if visits >= tier["MinVisits"]:
            tier["Games"].append({
                "Name": game.get("name"),
                "Visits": visits,
                "PlaceId": game.get("rootPlaceId"),
                "Status": status
            })
            break

with open("iceberg.json", "w", encoding="utf-8") as f:
    json.dump(organized, f, ensure_ascii=False)
