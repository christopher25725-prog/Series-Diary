import json, re, unicodedata, difflib, base64, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from names import canon, GENRES, link_shows

B = "build/"
X = json.load(open(B + "data_xlsx.json"))
D = json.load(open(B + "data_docx.json"))
checks = []  # the "please check" list


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]", "", s).strip()


def same_person(a, b):
    na, nb = norm(a), norm(b)
    if na == nb:
        return True
    ta, tb = set(na.split()), set(nb.split())
    if ta and tb and (ta <= tb or tb <= ta):
        return True
    return difflib.SequenceMatcher(None, na, nb).ratio() >= 0.8


def rank_match(rank_name, char):
    """Ranking names may be shorter ('Finch') but never a variant ('Possessed Cordelia')."""
    nr = norm(rank_name)
    for n in [char["name"]] + char.get("aliases", []):
        nc = norm(n)
        if nr == nc or (set(nr.split()) <= set(nc.split())) or difflib.SequenceMatcher(None, nr, nc).ratio() >= 0.85:
            return True
    return False


def pick_name(a, b):
    return a if len(a) >= len(b) else b


def season_key(label):
    l = norm(label)
    m = re.fullmatch(r"season\s*(\d+)", l)
    return f"season {int(m.group(1))}" if m else l


# ---------- rankings lookups (The TV List is the "finished product")
R = X["rankings"]
show_rank = {}
for it in R.get("Show Rankings", {}).get("items", []):
    c = canon(it.get("Show"))
    if c and isinstance(it.get("Rating"), (int, float)):
        show_rank[c] = float(it["Rating"])
season_rank = {}
for key in ("Best Seasons", "Worst Seasons"):
    for it in R.get(key, {}).get("items", []):
        c = canon(it.get("Show"))
        if c and isinstance(it.get("Rating"), (int, float)) and it.get("Season"):
            season_rank[(c, season_key(it["Season"]))] = float(it["Rating"])
char_rank = {}
for key, v in R.items():
    if "Character" in v["columns"]:
        for it in v["items"]:
            c = canon(it.get("Show"))
            if c and it.get("Character") and isinstance(it.get("Rating"), (int, float)):
                char_rank[(c, it["Character"])] = (float(it["Rating"]), key)

shows = {}
for title, s in X["shows"].items():
    shows[title] = {
        "id": slug(title), "title": title, "genres": GENRES.get(title, []), "status": None,
        "deepDive": False, "year": None, "dates": None, "poster": s["posterX"], "cast": s["castX"],
        "gallery": [], "rating": None, "ratingSrc": None, "sources": s["sources"], "collections": [],
        "seasons": [], "characters": [], "story": [], "thoughts": [], "intro": [],
        "topEpisodes": s["topEpisodes"], "journal": None,
    }
    for lab, se in sorted(s["seasons"].items(), key=lambda kv: kv[1]["order"]):
        shows[title]["seasons"].append({"label": lab, "key": season_key(lab), "score": None, "scoreSrc": None,
                                        "text": [], "episodes": se["episodes"], "extra": False})
    for name, ch in sorted(s["characters"].items(), key=lambda kv: kv[1]["order"]):
        shows[title]["characters"].append({"name": name, "aliases": [], "ratings": ch["ratings"], "overall": None,
                                           "overallSrc": None, "text": [], "notes": {}, "image": None})

for r in D:
    t = r["title"]
    if t not in shows:
        shows[t] = {"id": slug(t), "title": t, "genres": GENRES.get(t, []), "status": None, "deepDive": False,
                    "year": None, "dates": None, "poster": None, "cast": [], "gallery": [], "rating": None,
                    "ratingSrc": None, "sources": [], "collections": [], "seasons": [], "characters": [],
                    "story": [], "thoughts": [], "intro": [], "topEpisodes": [], "journal": None}
        checks.append(f"{t}: only found in the journal ({r['doc']}), no episode sheet")
    sh = shows[t]
    if sh["journal"]:
        checks.append(f"{t}: appears in two journals ({sh['journal']} and {r['doc']}) — kept both texts")
    sh["journal"] = r["doc"]
    sh["sources"].append(f"{r['doc']} › {r['list']}")
    sh.update({"status": r["status"], "deepDive": r["deepDive"] or sh["deepDive"], "year": r["year"], "dates": r["dates"]})
    sh["intro"] += r["intro"]
    sh["thoughts"] += r["thoughts"]
    sh["story"] += r["story"]
    sh["gallery"] += [g for g in r["gallery"] if g not in sh["gallery"]]
    if not sh["poster"]:
        sh["poster"] = r["posterD"]
    elif r["posterD"] and r["posterD"] != sh["poster"]:
        sh["gallery"].insert(0, r["posterD"])
    if r["overall"] is not None:
        sh["rating"], sh["ratingSrc"] = r["overall"], "journal"
    # seasons
    for e in r["seasons"]:
        k = season_key(e["label"])
        tgt = next((x for x in sh["seasons"] if x["key"] == k), None)
        if tgt is None:
            tgt = {"label": e["label"], "key": k, "score": None, "scoreSrc": None, "text": [], "episodes": [],
                   "extra": not k.startswith("season ")}
            sh["seasons"].append(tgt)
        tgt["score"], tgt["scoreSrc"] = e["score"], "journal"
        tgt["text"] += e["text"]
    # characters
    for c in r["characters"]:
        tgt = next((x for x in sh["characters"] if same_person(x["name"], c["name"])), None)
        if tgt is None:
            tgt = {"name": c["name"], "aliases": [], "ratings": {}, "overall": None, "overallSrc": None,
                   "text": [], "notes": {}, "image": None}
            sh["characters"].append(tgt)
        elif norm(tgt["name"]) != norm(c["name"]):
            new = pick_name(c["name"], tgt["name"])
            old = tgt["name"] if new == c["name"] else c["name"]
            tgt["aliases"].append(old)
            tgt["name"] = new
        tgt["image"] = tgt["image"] or c["imageD"]
        if c["overall"] is not None:
            tgt["overall"], tgt["overallSrc"] = c["overall"], "journal"
        tgt["text"] += c["text"]
        for se in c["seasons"]:
            if se["text"]:
                tgt["notes"][se["label"]] = se["text"]
            if se["score"] is not None:
                have = tgt["ratings"].get(se["label"])
                if have is None:
                    tgt["ratings"][se["label"]] = se["score"]
                elif have != se["score"]:
                    checks.append(f"{t} › {tgt['name']} {se['label']}: sheet says {have:g}, journal says {se['score']:g} — kept sheet")

# ---------- "Season N / Rewatch" journal entries become a rewatch of Season N
for t, sh in shows.items():
    for se in list(sh["seasons"]):
        m = re.match(r"(?i)season\s*(\d+)\s*/\s*rewatch", se["label"])
        if not m:
            continue
        base = next((x for x in sh["seasons"] if x["key"] == f"season {int(m.group(1))}"), None)
        if not base:
            continue
        base.setdefault("watches", []).append({"score": base["score"], "text": base["text"], "d": None})
        base["score"], base["text"] = se["score"], se["text"]
        sh["seasons"].remove(se)

# ---------- apply The TV List rankings on top (they win)
for t, sh in shows.items():
    if t in show_rank:
        if sh["rating"] is not None and sh["rating"] != show_rank[t]:
            checks.append(f"{t}: show rating {sh['rating']:g} in journal vs {show_rank[t]:g} in TV List rankings — kept TV List")
        sh["rating"], sh["ratingSrc"] = show_rank[t], "rankings"
    for se in sh["seasons"]:
        v = season_rank.get((t, se["key"]))
        if v is not None:
            if se["score"] is not None and se["score"] != v:
                checks.append(f"{t} › {se['label']}: {se['score']:g} in journal vs {v:g} in TV List season rankings — kept TV List")
            se["score"], se["scoreSrc"] = v, "rankings"
    for ch in sh["characters"]:
        for (cs, cn), (v, lst) in char_rank.items():
            if cs == t and rank_match(cn, ch):
                if ch["overall"] is not None and ch["overall"] != v:
                    checks.append(f"{t} › {ch['name']}: overall {ch['overall']:g} in journal vs {v:g} in '{lst}' — kept TV List")
                ch["overall"], ch["overallSrc"] = v, "rankings"
    for i, ch in enumerate(sh["characters"]):
        ch["id"] = sh["id"] + "--" + slug(ch["name"])

# ---------- status for shows without a journal entry
for t, sh in shows.items():
    if not sh["status"]:
        rated = sum(1 for s in sh["seasons"] for e in s["episodes"] if e["r"] is not None)
        sh["status"] = "Watching" if rated else "Watchlist"
        checks.append(f"{t}: no journal entry — status guessed as '{sh['status']}'")
    if not sh["genres"]:
        checks.append(f"{t}: no genre known")
    if not sh["poster"]:
        checks.append(f"{t}: no poster in your files — use 'Add image' in the app")

# ---------- collections
colls = []
for name, members in X["collections"].items():
    ids = [shows[m]["id"] for m in members if m in shows]
    colls.append({"id": slug(name), "name": name, "shows": ids})
    for m in members:
        if m in shows:
            shows[m]["collections"].append(slug(name))


# ---------- rankings & awards: attach show ids / character ids for linking
def find_char(show_title, cname):
    sh = shows.get(show_title)
    if not sh or not cname:
        return None
    for ch in sh["characters"]:
        if rank_match(cname, ch):
            return ch["id"]
    return None


rank_order = ["Show Rankings", "Best Seasons", "Worst Seasons", "Best Episodes", "Worst Episodes",
              "Best Main Characters", "Best Side Characters", "Best Villains",
              "Worst Main Characters", "Worst Side Characters", "Worst Villains"]
rankings = []
unmatched = []
for key in rank_order + [k for k in R if k not in rank_order]:
    if key not in R:
        continue
    v = R[key]
    items = []
    for it in v["items"]:
        c = canon(it.get("Show"))
        d = dict(it)
        d["showId"] = shows[c]["id"] if c in shows else None
        if c and not d["showId"]:
            checks.append(f"Ranking '{key}': show '{it.get('Show')}' not found")
        if "Character" in it:
            d["charId"] = find_char(c, it["Character"])
            if not d["charId"]:
                unmatched.append(f"{it['Character']} ({it.get('Show')})")
        items.append(d)
    rankings.append({"name": key, "columns": v["columns"], "items": items})

awards = []
for key, v in X["awards"].items():
    cats = []
    for cat in v["categories"]:
        ents = []
        for e in v["entries"].get(cat, []):
            linked = link_shows(e)
            cid = None
            m = re.match(r"^([^()]+?)\s*\(([^)]*)\)\s*$", e)
            if m and linked and "/" not in m.group(1) and "-" not in m.group(1):
                cid = find_char(linked[0], m.group(1).strip())
            ents.append({"text": e, "showIds": [shows[l]["id"] for l in linked if l in shows], "charId": cid})
        cats.append({"name": (cat or "").strip(), "entries": ents})
    awards.append({"name": key, "categories": cats})

print("ranked characters without a character entry:", unmatched)
for c in X["conflicts"]:
    checks.append(f"{c['show']} › {c['what']}: different in {c['kept']} and {c['other']} — kept {c['kept']}")
checks.append("Pachinko: second 'The Bear' table on the 'The BearPachinko' sheet was renamed to Pachinko (as you confirmed)")
checks.append("Yu-Gi-Oh! and Black Clover sheets were headed 'Balck Clover' — named by sheet instead")
checks.append("Character photos from the journals were matched by position — swap any wrong one with 'Change image'")

from names import CANON
aliases = {k: shows[v]["id"] for k, v in CANON.items() if v in shows}
aliases.update({t.lower(): sh["id"] for t, sh in shows.items()})
data = {"shows": sorted(shows.values(), key=lambda s: s["title"].lower()), "collections": colls,
        "rankings": rankings, "awards": awards, "checks": checks, "aliases": aliases}
used = set()
for s in data["shows"]:
    used |= {s["poster"]} | set(s["cast"]) | set(s["gallery"]) | {c["image"] for c in s["characters"]}
used.discard(None)
images = {h: "data:image/jpeg;base64," + base64.b64encode(open(B + f"img/{h}.jpg", "rb").read()).decode() for h in sorted(used)}
json.dump(data, open(B + "seed.json", "w"), ensure_ascii=False)
json.dump(images, open(B + "images.json", "w"))
print("shows", len(data["shows"]), "chars", sum(len(s["characters"]) for s in data["shows"]),
      "eps", sum(1 for s in data["shows"] for se in s["seasons"] for e in se["episodes"] if e["r"] is not None),
      "images", len(images), "seed KB", os.path.getsize(B + "seed.json") // 1024, "img KB", os.path.getsize(B + "images.json") // 1024)
print("\n".join(checks))
