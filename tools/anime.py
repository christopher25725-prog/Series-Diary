# Adds Christopher's MyAnimeList list to the Series Diary data (seed.json).
# Inputs (beside the other build files):
#   animelist.xml     – his MyAnimeList export
#   mal_lookup.json   – per anime: [English title, poster path, genres, related ids, first aired] from MyAnimeList's public API
# Keeps what he watched (no Plan to Watch, no drops after 1–2 episodes), folds seasons into one show,
# movies / OVAs / specials become extras, and anime already in the diary get merged instead of doubled.
import json, re, unicodedata, os, sys
import xml.etree.ElementTree as ET

B = "build/"     # seed.json lives here
IN = "input/"   # animelist.xml and mal_lookup.json
if not os.path.exists(IN + "animelist.xml") or not os.path.exists(IN + "mal_lookup.json"):
    print("anime: no list, skipped"); sys.exit(0)

seed = json.load(open(B + "seed.json"))
look = {int(k): v for k, v in json.load(open(IN + "mal_lookup.json")).items()}
IMG = "https://cdn.myanimelist.net/images/anime/"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

def norm(t):
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower().replace("&", "and")
    t = re.sub(r"[^a-z0-9]+", " ", t).strip()
    return re.sub(r"^the ", "", t)

def slug(t):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower())).strip("-") or "anime"

def txt(a, k): return (a.findtext(k) or "").strip()

def date(v):
    return None if not re.match(r"^\d{4}-\d{2}-\d{2}$", v) or v.startswith("0000") else v.replace("-00", "-01")

entries = []
for a in ET.parse(IN + "animelist.xml").getroot().findall("anime"):
    e = {"id": int(txt(a, "series_animedb_id")), "title": txt(a, "series_title"), "type": txt(a, "series_type") or "TV",
         "total": int(txt(a, "series_episodes") or 0), "watched": int(txt(a, "my_watched_episodes") or 0),
         "start": date(txt(a, "my_start_date")), "end": date(txt(a, "my_finish_date")), "score": int(txt(a, "my_score") or 0) or None,
         "status": txt(a, "my_status"), "times": int(txt(a, "my_times_watched") or 0), "comment": txt(a, "my_comments")}
    if e["status"] == "Plan to Watch" or (e["status"] == "Dropped" and e["watched"] <= 2):
        continue
    entries.append(e)

def info(e):
    v = look.get(e["id"]) or ["", "", "", "", ""]
    rel = [(r[0], int(r[1:])) for r in (v[3] or "").split() if r]
    return {"en": v[0] or None, "img": (IMG + v[1]) if v[1] else None, "genres": [g for g in (v[2] or "").split("|") if g], "rel": rel, "aired": v[4] or None}

# ---- group seasons, movies and extras of the same story
byid = {e["id"]: e for e in entries}
parent = {e["id"]: e["id"] for e in entries}
def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]; x = parent[x]
    return x
LINK = set("SPRDMF")   # sequel, prequel, parent story, side story, summary, full story
for e in entries:
    for r, other in info(e)["rel"]:
        if r in LINK and other in byid:
            parent[find(other)] = find(e["id"])
groups = {}
for e in entries:
    groups.setdefault(find(e["id"]), []).append(e)

MAIN = {"TV", "ONA"}
LAB = {"TV": "TV", "ONA": "Web series", "OVA": "OVA", "Movie": "Movie", "Special": "Special", "TV Special": "Special", "Music": "Music video"}
STATUS = {"Completed": "Finished", "Watching": "Watching", "On-Hold": "On Hold", "Dropped": "Dropped"}

def clean(t):
    return re.sub(r"[:\s-]*(season\s*1|1st season|part\s*1)$", "", t or "", flags=re.I).strip()

def build(group):
    air = lambda e: (info(e)["aired"] or (e["start"] or "")[:7] or "9999") + "%09d" % e["id"]
    group.sort(key=air)
    mains = [e for e in group if e["type"] in MAIN]
    root = mains[0] if mains else group[0]
    en = clean(info(root)["en"]); ja = clean(root["title"])
    parts_only = not mains and len(group) > 1
    if parts_only:   # a run of films / OVAs: the show is their shared name, each film is a part
        def common(names):
            names = [n for n in names if n]
            if len(names) < 2: return ""
            p = os.path.commonprefix(names)
            return re.sub(r"[\s:：\-–]*(chapter|movie|part|vol\.?|episode)?\s*\d*[\s:：\-–]*$", "", p, flags=re.I).strip()
        en = common([info(e)["en"] for e in group]) or en
        ja = common([e["title"] for e in group]) or ja
    title = en or ja
    alt = ja if en and norm(en) != norm(ja) else None
    roots = [x for x in [en if parts_only else info(root)["en"], ja if parts_only else root["title"]] if x]

    def rest(e):
        for nm in [x for x in [info(e)["en"], e["title"]] if x]:
            for r in roots:
                if nm.strip().lower().startswith(r.strip().lower()):
                    return re.sub(r"^[\s:：\-–!.]+", "", nm.strip()[len(r.strip()):]).strip()
        return info(e)["en"] or e["title"]

    main_list = mains or (group if parts_only else [group[0]])
    extras = [e for e in group if e not in main_list]
    seasons, seen = [], {}
    for e, is_main in [(x, True) for x in main_list] + [(x, False) for x in extras]:
        r = re.sub(r"^(the\s+)?movie\s*[:\-–]?\s*", "", rest(e), flags=re.I).strip() if e["type"] == "Movie" else rest(e)
        m = re.match(r"^(\d+)(st|nd|rd|th)?\s*season$|^season\s*(\d+)$", r, re.I)
        num = int(r) if r.isdigit() else int(m.group(1) or m.group(3)) if m else {"ii": 2, "iii": 3, "iv": 4, "v": 5}.get(r.lower())
        y = re.match(r"^\((\d{4})\)$", r)
        name = f"Season {num}" if num else f"{y.group(1)} series" if y else (r[:1].upper() + r[1:] if r else "")
        if name and not re.search(r"[A-Za-z0-9]", name): name = f"Season {main_list.index(e) + 1}" if e in main_list else ""
        if is_main and parts_only:
            label = name or LAB.get(e["type"], e["type"])
        elif is_main:
            label = (LAB.get(e["type"], e["type"]) if len(group) == 1 and e["type"] not in MAIN else name or "Season 1")
        else:
            label = LAB.get(e["type"], e["type"]) + (": " + r if r else "")
        k = label.lower()
        if k in seen:
            seen[k] += 1; label += f" ({seen[k]})"
        else:
            seen[k] = 1
        seasons.append({"label": label, "key": label.lower(), "score": e["score"], "scoreSrc": "mal", "episodes": [], "extra": not is_main,
                        "text": [{"k": "p", "x": l.strip()} for l in e["comment"].split("\n") if l.strip()],
                        "mal": {"id": e["id"], "title": info(e)["en"] or e["title"], "type": e["type"], "watched": e["watched"], "total": e["total"], "rewatched": e["times"]}})

    st = [e["status"] for e in group]
    last = (mains or group)[-1]
    status = "Watching" if "Watching" in st else "On Hold" if "On-Hold" in st else STATUS.get(last["status"], "Finished")
    scores = [e["score"] for e in main_list if e["score"]]
    starts = sorted(e["start"] for e in group if e["start"]); ends = sorted(e["end"] for e in group if e["end"])
    s_d = starts[0] if starts else None; e_d = ends[-1] if ends and status == "Finished" else None
    to = lambda iso: {"y": int(iso[:4]), "m": int(iso[5:7]), "d": int(iso[8:10])} if iso else None
    pretty = lambda iso: f"{int(iso[8:10])} {MONTHS[int(iso[5:7]) - 1]} {iso[:4]}"
    dates = {"raw": " – ".join(pretty(x) for x in [s_d, e_d] if x), "start": to(s_d), "end": to(e_d)} if s_d or e_d else None
    genres = []
    for e in group:
        for g in info(e)["genres"]:
            if g not in genres: genres.append(g)
    names = {norm(x) for e in group for x in [e["title"], info(e)["en"]] if x} | {norm(title)} | ({norm(alt)} if alt else set())
    return {"title": title, "alt": alt, "genres": ["Anime"] + genres[:5], "status": status, "dates": dates,
            "year": str(e_d[:4]) if e_d else None, "poster": info(root)["img"], "rating": round(sum(scores) / len(scores), 1) if scores else None,
            "ratingSrc": "mal" if scores else None, "seasons": seasons, "mal": {"ids": [e["id"] for e in group]}, "_names": names,
            "_year": (info(root)["aired"] or "")[:4]}

def existing(a):
    for s in seed["shows"]:
        if s.get("mal"): continue
        animated = any(g in ("Anime", "Animation") for g in s.get("genres") or [])
        for t in [s["title"], s.get("alt")]:
            if not t: continue
            k = norm(t); k2 = re.sub(r" series$", "", k)
            if k in a["_names"] or k2 in a["_names"] or (animated and len(k2) > 3 and any(n.startswith(k2 + " ") for n in a["_names"])):
                return s
    return None

built = [build(g) for g in groups.values()]
dup = {}
for a in built: dup[norm(a["title"])] = dup.get(norm(a["title"]), 0) + 1
for a in built:
    if dup[norm(a["title"])] > 1 and a["_year"]: a["title"] += f" ({a['_year']})"
    if a["alt"] and norm(a["alt"]) == norm(a["title"]): a["alt"] = None
taken = {s["id"] for s in seed["shows"]}
made, merged = [], []
for a in sorted(built, key=lambda a: a["title"]):
    ex = existing(a)
    if ex:   # one of his own shows: keep his seasons and ratings, add what's missing
        if not ex.get("poster"): ex["poster"] = a["poster"]
        if not ex.get("alt") and a["alt"]: ex["alt"] = a["alt"]
        if "Anime" not in ex["genres"]: ex["genres"].append("Anime")
        ex["anime"] = True
        ex["malIds"] = sorted(set(ex.get("malIds", []) + a["mal"]["ids"]))
        merged.append((ex["title"], a["title"]))
        continue
    sid = slug(a["title"]); base, n = sid, 2
    while sid in taken: sid = f"{base}-{n}"; n += 1
    taken.add(sid)
    a.pop("_names"); a.pop("_year")
    seed["shows"].append({"id": sid, "deepDive": False, "cast": [], "gallery": [], "sources": ["MyAnimeList"], "collections": [],
                          "characters": [], "story": [], "thoughts": [], "intro": [], "topEpisodes": [], "journal": None, "anime": True, **a})
    made.append(a["title"])

json.dump(seed, open(B + "seed.json", "w"), ensure_ascii=False)
missing = [e["id"] for e in entries if e["id"] not in look]
print(f"anime: {len(entries)} watched entries -> {len(made)} new shows, {len(merged)} merged into existing ({', '.join(sorted({m[0] for m in merged}))})"
      + (f"; {len(missing)} without MyAnimeList details" if missing else ""))
