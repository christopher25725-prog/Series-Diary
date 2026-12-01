import openpyxl, json, re, io, sys, os, hashlib
from openpyxl.utils import range_boundaries
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from names import canon

UP = "input/"
IMG = "build/img/"
os.makedirs(IMG, exist_ok=True)

FILES = [  # (file, source label, priority)
    ("The_TV_List.xlsx", "The TV List", 3),
    ("Current_Shows.xlsx", "Current Shows", 2),
    ("Sci_Fi_List.xlsx", "Sci-Fi List", 1),
    ("Horror_Mystery_Lists.xlsx", "Horror/Mystery Lists", 1),
    ("Thriller_List.xlsx", "Thriller List", 1),
    ("Fantasy_List.xlsx", "Fantasy List", 1),
    ("Cartoon_List.xlsx", "Cartoon List", 1),
    ("Drama_Sitcom_List.xlsx", "Drama/Sitcom List", 1),
]
SPECIAL = {"Main S.", "Main C.", "Awards", "Yearly Awards"}
COLLECTION_NAMES = {"Whedon-verse": "Whedon-verse", "Joss Whedon": "Whedon-verse",
                    "Paramount Shows": "Paramount Shows", "A World of Ice and Fire": "A World of Ice and Fire",
                    "Secret Service": "Secret Service", "Star Wars": "Star Wars", "Stargate": "Stargate"}


def num(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def clean(v):
    if v is None:
        return None
    s = re.sub(r"\s+", " ", str(v)).strip()
    return s or None


from extract_xlsx_img import save_img
from comments import load_comments
from openpyxl.utils import get_column_letter

EP_NOTES = {}    # (show, season, ep) -> (prio, comment)
CHAR_NOTES = {}  # (show, char, season or "") -> (prio, comment)


def keep_note(store, key, prio, c):
    old = store.get(key)
    if old is None or prio > old[0] or (prio == old[0] and len(c["text"]) > len(old[1]["text"])):
        store[key] = (prio, c)


def split_title(text):
    lines = text.strip().split("\n")
    first = lines[0].strip()
    if first.endswith(":") and len(first) <= 90:
        return first[:-1].strip(), "\n".join(lines[1:]).strip()
    if len(lines) == 1 and len(first) <= 60 and not first.endswith((".", "!", "?")):
        return first, ""
    return None, text.strip()


def table_rows(ws, t):
    c1, r1, c2, r2 = range_boundaries(t.ref)
    rows = [[ws.cell(r, c).value for c in range(c1, c2 + 1)] for r in range(r1, r2 + 1)]
    n_tot = t.totalsRowCount or 0
    if n_tot:
        rows = rows[:-n_tot]
    return (c1, r1, c2, r2), rows


out = {"shows": {}, "conflicts": [], "rankings": {}, "awards": {}, "collections": {}, "notes": []}


def show_entry(title):
    return out["shows"].setdefault(title, {"title": title, "sources": [], "seasons": {}, "characters": {},
                                            "posterX": None, "castX": [], "topEpisodes": [], "_prio": {}})


for fname, label, prio in FILES:
    wb = openpyxl.load_workbook(UP + fname, data_only=True)
    COMMENTS = load_comments(UP + fname)
    for ws in wb.worksheets:
        cm = COMMENTS.get(ws.title, {})
        if ws.title in SPECIAL:
            continue
        tabs = []
        for t in ws.tables.values():
            box, rows = table_rows(ws, t)
            hdr = [clean(h) for h in rows[0]]
            body = rows[1:]
            first_col_text = sum(1 for r in body if isinstance(r[0], str) and r[0].strip() and num(r[0]) is None)
            first_col_num = sum(1 for r in body if num(r[0]) is not None)
            is_char = (hdr[0] or "").lower().startswith("character") or first_col_text > first_col_num
            tabs.append({"box": box, "hdr": hdr, "body": body, "char": is_char, "name": t.name})
        show_tabs = [t for t in tabs if not t["char"]]
        # --- resolve show title for each show table
        for t in show_tabs:
            raw = t["hdr"][0]
            title = canon(raw)
            # Fixes for copy-paste headers (confirmed by user / by sheet context)
            if ws.title == "The BearPachinko" and t["box"][0] > 1:
                title = "Pachinko"
            if ws.title == "Yu Gi Oh":
                title = "Yu-Gi-Oh!"
            if ws.title == "Gen Z Shonen":
                title = "Black Clover"
            if not title:
                out["notes"].append(f"Unknown show header '{raw}' in {label} / {ws.title} — kept as is")
                title = raw
            t["title"] = title
        # --- attach character tables to the nearest show table above with overlapping columns
        for t in tabs:
            if not t["char"]:
                continue
            c1, r1, c2, r2 = t["box"]
            best = None
            for s in show_tabs:
                sc1, sr1, sc2, sr2 = s["box"]
                if sr2 < r1 and not (sc2 < c1 or sc1 > c2):
                    if best is None or sr2 > best["box"][3]:
                        best = s
            if not best:  # e.g. Gargoyles: character table sits to the right of the show table
                side = [s for s in show_tabs if not (s["box"][3] < r1 or s["box"][1] > r2)]
                if len(side) == 1 or len(show_tabs) == 1:
                    best = (side or show_tabs)[0]
            t["title"] = best["title"] if best else None
            if not best:
                out["notes"].append(f"Character table {t['name']} in {label}/{ws.title} has no show")
        # --- collections
        coll = COLLECTION_NAMES.get(ws.title)
        if coll:
            lst = out["collections"].setdefault(coll, [])
            for s in show_tabs:
                if s["title"] not in lst:
                    lst.append(s["title"])
        # --- write data
        for t in tabs:
            title = t.get("title")
            if not title:
                continue
            sh = show_entry(title)
            src = f"{label} › {ws.title}"
            if src not in sh["sources"]:
                sh["sources"].append(src)
            cols = t["hdr"][1:]
            if not t["char"]:
                key = ("eps",)
                for ci, season in enumerate(cols):
                    if not season:
                        continue
                    if season.lower().startswith("top"):
                        for r in t["body"]:
                            if clean(r[ci + 1]):
                                sh["topEpisodes"].append(clean(r[ci + 1]))
                        continue
                    eps = []
                    for ri, r in enumerate(t["body"]):
                        epn = num(r[0])
                        epn = int(epn) if epn else ri + 1
                        ref = get_column_letter(t["box"][0] + 1 + ci) + str(t["box"][1] + 1 + ri)
                        if ref in cm:
                            keep_note(EP_NOTES, (title, season, epn), prio, cm[ref])
                        v = r[ci + 1]
                        n = num(v)
                        if n is not None:
                            eps.append({"n": epn, "r": n})
                        elif clean(v):
                            eps.append({"n": epn, "r": None, "note": clean(v)})
                    prev = sh["seasons"].get(season)
                    pp = sh["_prio"].get(("s", season), 0)
                    if prev and prev["episodes"] and eps:
                        a = {e["n"]: e["r"] for e in prev["episodes"]}
                        b = {e["n"]: e["r"] for e in eps}
                        diff = [k for k in set(a) | set(b) if a.get(k) != b.get(k)]
                        if diff:
                            out["conflicts"].append({"show": title, "what": f"{season} episode ratings",
                                                     "eps": sorted(diff)[:12], "kept": label if prio >= pp else prev["src"],
                                                     "other": prev["src"] if prio >= pp else label})
                    if prev is None or (prio >= pp and eps) or (not prev["episodes"] and eps):
                        sh["seasons"][season] = {"label": season, "episodes": eps, "src": label, "order": ci}
                        sh["_prio"][("s", season)] = prio
            else:
                for r in t["body"]:
                    name = clean(r[0])
                    if not name:
                        continue
                    rat = {}
                    ri = t["body"].index(r)
                    rowno = t["box"][1] + 1 + ri
                    nref = get_column_letter(t["box"][0]) + str(rowno)
                    if nref in cm:
                        keep_note(CHAR_NOTES, (title, name, ""), prio, cm[nref])
                    for ci, season in enumerate(cols):
                        ref = get_column_letter(t["box"][0] + 1 + ci) + str(rowno)
                        if season and ref in cm:
                            keep_note(CHAR_NOTES, (title, name, season), prio, cm[ref])
                        if season and num(r[ci + 1]) is not None:
                            rat[season] = num(r[ci + 1])
                    ch = sh["characters"].get(name)
                    pp = sh["_prio"].get(("c", name), 0)
                    if ch and ch["ratings"] and rat and ch["ratings"] != rat:
                        out["conflicts"].append({"show": title, "what": f"character '{name}' ratings",
                                                 "kept": label if prio >= pp else ch["src"],
                                                 "other": ch["src"] if prio >= pp else label})
                    if ch is None or (prio >= pp and rat) or (not ch["ratings"] and rat):
                        sh["characters"][name] = {"name": name, "ratings": rat, "src": label,
                                                  "order": len(sh["characters"]) if ch is None else ch["order"]}
                        sh["_prio"][("c", name)] = prio
        # --- images: right of a table (rows overlap) or directly below it
        for im in ws._images:
            a = im.anchor._from
            col, row = a.col + 1, a.row + 1
            best, bestd = None, None
            for t in tabs:
                c1, r1, c2, r2 = t["box"]
                if c2 < col and r1 - 1 <= row <= r2 + 1:
                    d = col - c2
                elif c1 <= col <= c2 and r2 < row <= r2 + 3:
                    d = 0.5
                elif c1 < col <= c2 and r1 <= row <= r2 and not t["char"]:
                    d = 0.8  # anchored inside the right edge of a table
                else:
                    continue
                if bestd is None or d < bestd:
                    best, bestd = t, d
            if not best or not best.get("title"):
                out["notes"].append(f"Unplaced image in {label}/{ws.title} at col {col} row {row}")
                continue
            data = im._data()
            w, h = Image.open(io.BytesIO(data)).size
            sh = show_entry(best["title"])
            if not best["char"] and (h >= w * 1.1 or not sh["posterX"]):
                pr = sh.get("_pp", 0)
                if not sh["posterX"] or (h >= w * 1.1 and prio > pr) or (sh.get("_pland") and h >= w * 1.1):
                    sh["posterX"] = save_img(data, "poster")
                    sh["_pp"] = prio
                    sh["_pland"] = h < w * 1.1
            else:
                hsh = save_img(data, "cast")
                if hsh not in sh["castX"]:
                    sh["castX"].append(hsh)

    # ---------- special sheets (TV List)
    if label == "The TV List":
        for sname in ["Main S.", "Main C."]:
            ws = wb[sname]
            for t in ws.tables.values():
                box, rows = table_rows(ws, t)
                c1, r1 = box[0], box[1]
                title = None
                for c in range(c1, 0, -1):
                    v = clean(ws.cell(r1 - 1, c).value)
                    if v:
                        title = v
                        break
                hdr = [clean(h) for h in rows[0]]
                items = []
                for r in rows[1:]:
                    d = {hdr[i]: (clean(r[i]) if not isinstance(r[i], (int, float)) else r[i]) for i in range(len(hdr)) if hdr[i]}
                    if any(v not in (None, "") for k, v in d.items() if k != "Place"):
                        items.append(d)
                out["rankings"][title] = {"sheet": sname, "columns": hdr, "items": items, "order": c1}
        for sname in ["Awards", "Yearly Awards"]:
            ws = wb[sname]
            for t in ws.tables.values():
                box, rows = table_rows(ws, t)
                hdr = [clean(h) for h in rows[0]]
                cats = {}
                for i, cat in enumerate(hdr[1:], start=1):
                    vals = [clean(r[i]) for r in rows[1:] if clean(r[i])]
                    cats[cat] = vals
                key = "All Time" if sname == "Awards" else str(hdr[0])
                out["awards"][key] = {"categories": hdr[1:], "entries": cats}

# ---- attach comments: episode reviews (with episode titles + dates) and character notes
n_ep = n_ch = 0
for (title, season, epn), (_, c) in EP_NOTES.items():
    se = out["shows"][title]["seasons"].get(season)
    if not se:
        continue
    ep = next((e for e in se["episodes"] if e["n"] == epn), None)
    if ep is None:
        ep = {"n": epn, "r": None}
        se["episodes"].append(ep)
        se["episodes"].sort(key=lambda e: e["n"])
    t, rev = split_title(c["text"])
    if t: ep["t"] = t
    if rev: ep["rev"] = rev
    if c["date"]: ep["d"] = c["date"]
    ep.pop("note", None)
    n_ep += 1
for (title, name, season), (_, c) in CHAR_NOTES.items():
    ch = out["shows"][title]["characters"].get(name)
    if ch:
        ch.setdefault("cnotes", {})[season] = c["text"]
        n_ch += 1
print("episode comments attached:", n_ep, "character comments:", n_ch)

for sh in out["shows"].values():
    for k in [k for k in sh if k.startswith("_")]:
        del sh[k]
json.dump(out, open("build/data_xlsx.json", "w"), ensure_ascii=False, indent=1)
print("shows:", len(out["shows"]))
for t, sh in sorted(out["shows"].items()):
    rated = sum(1 for s in sh["seasons"].values() for e in s["episodes"] if e["r"] is not None)
    print(f"  {t:32} seasons={len(sh['seasons']):2} rated_eps={rated:3} chars={len(sh['characters']):2} poster={'Y' if sh['posterX'] else '-'} cast={len(sh['castX'])} top={len(sh['topEpisodes'])}")
print("conflicts:", len(out["conflicts"]))
for c in out["conflicts"]:
    print("  ", c)
print("rankings:", list(out["rankings"]))
print("awards:", {k: len(v["categories"]) for k, v in out["awards"].items()})
print("collections:", out["collections"])
print("notes:", *out["notes"], sep="\n  ")
