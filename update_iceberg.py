all_games = []
seen_universes = set()
for i in range(0, len(universe_ids), 100):
    batch = ",".join(universe_ids[i:i+100])
    data = []
    for base_url in ["https://roblox.com", "https://roproxy.com"]:
        try:
            url = f"{base_url}/v1/games?universeIds={batch}"
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode()).get("data", [])
                if data:
                    break
        except Exception as e:
            print(f"Batch failed on {base_url}: {e}")

    for game in data:
        uid = game.get("id")
        if uid and uid not in seen_universes:
            seen_universes.add(uid)
            all_games.append(game)
    time.sleep(0.4)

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

print(f"Done! Saved {len(all_games)} games to iceberg.json")
