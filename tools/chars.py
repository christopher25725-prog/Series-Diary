# Adds the main characters (name + picture) to shows that have none yet, ready to be rated.
# Input: characters.json – per show id: [[name, picture, [other names]], ...] from AniList (anime) and TVmaze (TV shows).
import json, os, re, sys, unicodedata

B = "build/"     # seed.json lives here
IN = "input/"   # characters.json
if not os.path.exists(IN + "characters.json"):
    print("characters: no list, skipped"); sys.exit(0)
seed = json.load(open(B + "seed.json")); look = json.load(open(IN + "characters.json"))
IMG = "https://s4.anilist.co/file/anilistcdn/character/large/"
slug = lambda t: re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()).strip("-") or "character"
n = shows = 0
for s in seed["shows"]:
    if s["characters"] or s["id"] not in look: continue
    used = set()
    for name, pic, *al in look[s["id"]]:
        base = cid = s["id"] + "--" + slug(name); k = 2
        while cid in used: cid = f"{base}-{k}"; k += 1
        used.add(cid)
        s["characters"].append({"id": cid, "name": name, "aliases": al[0] if al else [], "ratings": {}, "overall": None, "overallSrc": None, "text": [], "notes": {},
                                "image": (pic if pic.startswith("http") else IMG + pic) if pic else None})
    s["autoChars"] = True; shows += 1; n += len(s["characters"])
json.dump(seed, open(B + "seed.json", "w"), ensure_ascii=False)
print(f"characters: {n} added to {shows} shows")
