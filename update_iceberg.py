import json
import os
import re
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
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json,text/html",
}

def format_visits(v):
    if v >= 1_000_000_000:
        return f"{int(v / 100_000_000) / 10:.1f}B"
    if v >= 1_000_000:
        return f"{int(v / 100_000) / 10:.1f}M"
    if v >= 1_000:
        return f"{int(v / 100) / 10:.1f}K"
    return str(v)

def fetch_universe_id(pid):
    for base in ["https://apis.roblox.com", "https://roproxy.com"]:
        try:
            url = f"{base}/universes/v1/places/{pid}/universe"
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=10) as resp:
                uid = json.loads(resp.read().decode()).get("universeId")
                if uid and str(uid) != str(pid):
                    return int(uid)
        except Exception:
            pass
    return None

def fetch_games_batch(uid_list):
    batch = ",".join(uid_list)
    for base_url in ["https://games.roblox.com", "https://roproxy.com"]:
        try:
            url = f"{base_url}/v1/games?universeIds={batch}"
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=15) as resp:
                return json.loads(resp.read().decode()).get("data", [])
        except Exception:
            pass
    return None

def check_is_privated(game_obj):
    # Check API fields first
    if game_obj.get("privacyType") == "Private":
        return True
    if game_obj.get("isPlayable") is False:
        return True
    reason = str(game_obj.get("reasonProhibited") or "")
    if reason and reason != "None":
        return True

    # Fallback: check game webpage HTML for privated/unplayable flag
    pid = game_obj.get("rootPlaceId")
    if pid:
        try:
            req = urllib.request.Request(f"https://roblox.com{pid}", headers=HEADERS)
            with urllib.request.urlopen(req, timeout=8) as resp:
                html = resp.read().decode("utf-8", errors="ignore")
                if 'data-is-playable="false"' in html or '"isPlayable":false' in html or "The experience is private" in html:
                    return True
        except Exception:
            pass
    return False

CACHE_FILE = "place_to_universe.json"
place_map = {}

if os.path.exists(CACHE_FILE):
    with open(CACHE_FILE, "r", encoding="utf-8") as f:
        loaded = json.load(f)
        if isinstance(loaded, dict):
            place_map = {
                str(k).strip(): int(v)
                for k, v in loaded.items()
                if str(v).isdigit() and str(k).strip() != str(v).strip()
            }

with open("ids.txt", "r", encoding="utf-8") as f:
    place_ids = list(dict.fromkeys(re.findall(r"\d+", f.read())))

new_lookups = 0
for pid in place_ids:
    if pid not in place_map:
        uid = fetch_universe_id(pid)
        if uid:
            place_map[pid] = uid
            new_lookups += 1
            if new_lookups % 50 == 0:
                with open(CACHE_FILE, "w", encoding="utf-8") as f:
                    json.dump(place_map, f)
        time.sleep(0.2)

with open(CACHE_FILE, "w", encoding="utf-8") as f:
    json.dump(place_map, f)

universe_ids = list(dict.fromkeys(str(place_map[pid]) for pid in place_ids if pid in place_map))

all_games = []
seen_universes = set()
for i in range(0, len(universe_ids), 25):
    chunk = universe_ids[i:i+25]
    data = fetch_games_batch(chunk)

    # If a batch of 25 fails due to 1 invalid ID, rescue the remaining 24 individually
    if data is None:
        data = []
        for single_uid in chunk:
            single_res = fetch_games_batch([single_uid])
            if single_res:
                data.extend(single_res)
            time.sleep(0.1)

    for game in data:
        uid = game.get("id")
        if uid and uid not in seen_universes:
            seen_universes.add(uid)
            all_games.append(game)
    time.sleep(0.25)

all_games.sort(key=lambda g: g.get("visits", 0), reverse=True)

organized = [{"Name": t["Name"], "MinVisits": t["MinVisits"], "Games": []} for t in TIERS]
for game in all_games:
    raw_name = game.get("name", "Unknown")
    visits = game.get("visits", 0)
    display_name = f"{raw_name} ({format_visits(visits)})"
    status = "privated" if check_is_privated(game) else "public"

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

print(f"SUCCESS! Saved {len(all_games)} games into iceberg.json")
