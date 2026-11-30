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

CACHE_FILE = "place_to_universe.json"

if os.path.exists(CACHE_FILE):
    with open(CACHE_FILE, "r", encoding="utf-8") as f:
        place_map = json.load(f)
else:
    place_map = {}

with open("ids.txt", "r", encoding="utf-8") as f:
    place_ids = [line.strip() for line in f if line.strip().isdigit()]

print(f"Loaded {len(place_ids)} Place IDs from ids.txt")

new_lookups = 0
for pid in place_ids:
    if pid not in place_map:
        url = f"https://roblox.com{pid}/universe"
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

print(f"Mapped {len(place_map)} total Place IDs to Universe IDs")

universe_ids = list({str(place_map[pid]) for pid in place_ids if pid in place_map})

all_games = []
for i in range(0, len(universe_ids), 100):
    batch = ",".join(universe_ids[i:i+100])
    url = f"https://roblox.com{batch}"
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode()).get("data", [])
            all_games.extend(data)
    except Exception as e:
        print(f"Batch failed: {e}")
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

print(f"Done! Saved {len(all_games)} games to iceberg.json")
