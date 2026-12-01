import docx, re, json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from names import canon
from extract_xlsx_img import save_img  # shared image saver

UP = "input/"
DOCS = [
    ("TV_Journal_2024.docx", "TV Journal 2024"),
    ("TV_Journal_2025.docx", "TV Journal 2025"),
    ("Current_Shows.docx", "Current Shows"),
    ("Not_Airing_atm.docx", "Not Airing atm"),
    ("Offscreen.docx", "Offscreen"),
    ("Deep_Dives.docx", "Deep Dives"),
]
RATED = re.compile(r"^(?P<label>[^()]{1,80}?)\s*\(\s*(?P<score>\d+(?:[.,]\d+)?)?\s*/\s*(?:10)?\s*\)\s*:?\s*(?P<rest>.*)$", re.S)
PLAIN = re.compile(r"^(?P<label>[^():]{1,45}):\s*(?P<rest>.*)$", re.S)
SECTION = {"season ratings": "seasons", "character breakdown": "characters",
           "story breakdown": "story", "overall thoughts": "thoughts"}


def status_for(doc, h1):
    h = (h1 or "").lower()
    y = re.search(r"(20\d\d)", h)
    if "deep dive" in h:
        return "Finished", True, y.group(1) if y else None
    if h.startswith("shows ("):
        return "Finished", False, y.group(1) if y else None
    if doc == "Not Airing atm":
        return "On Hold", False, None
    if doc == "Offscreen":
        return "Offscreen", False, None
    return "Watching", False, None


def parse_dates(s, year):
    parts = re.split(r"\s*[–-]\s*", s.strip(), maxsplit=1)
    out = []
    for p in parts:
        m = re.match(r"(\d{1,2})\.(\d{1,2})\.?(\d{2,4})?", p.strip())
        if not m:
            out.append(None)
            continue
        d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
        if y:
            y = int(y) + (2000 if len(y) == 2 else 0)
        out.append({"d": d, "m": mo, "y": y})
    while len(out) < 2:
        out.append(None)
    start, end = out[0], out[1]
    # journals: fill the missing year from the journal year
    if year:
        for x in (start, end):
            if x and not x["y"]:
                x["y"] = int(year)
        if start and end and start["y"] == end["y"] and (start["m"], start["d"]) > (end["m"], end["d"]):
            start["y"] -= 1
    return {"raw": s.strip(), "start": start, "end": end}


def score(v):
    if v is None:
        return None
    f = float(v.replace(",", "."))
    return None if f == 0 else f


def para_images(p, docobj):
    out = []
    for blip in p._p.xpath(".//a:blip"):
        rid = blip.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed")
        if rid and rid in docobj.part.related_parts:
            out.append(docobj.part.related_parts[rid].blob)
    return out


reviews = []
for fname, docname in DOCS:
    d = docx.Document(UP + fname)
    h1 = None
    cur = None          # current show review
    sec = None          # section key
    target = None       # list of blocks receiving free text
    char = None
    story_group = None
    last_season_no = 0
    for p in d.paragraphs:
        t = p.text.strip()
        st = p.style.name
        imgs = para_images(p, d)
        if st == "Heading 1":
            h1 = t
            continue
        if st == "Heading 2":
            m = RATED.match(t)
            raw = m.group("label").strip() if m else t
            stt, deep, yr = status_for(docname, h1)
            cur = {"rawTitle": raw, "title": canon(raw) or raw, "doc": docname, "list": h1,
                   "status": stt, "deepDive": deep, "year": yr,
                   "overall": score(m.group("score")) if m else None, "dates": None, "posterD": None,
                   "seasons": [], "characters": [], "story": [], "thoughts": [], "intro": [], "gallery": []}
            reviews.append(cur)
            sec, target, char, story_group = "intro", cur["intro"], None, None
            continue
        if cur is None:
            continue
        # ---------- images
        if st == "Heading 3" or (t.rstrip(":").strip().lower() in SECTION and len(t) < 30):
            key = SECTION.get(t.rstrip(":").strip().lower())
            sec, char, story_group = key or "other", None, None
            target = cur["thoughts"] if key == "thoughts" else None
            last_season_no = 0
            if not key:
                cur["thoughts"].append({"k": "h", "x": t.rstrip(":")})
                target = cur["thoughts"]
            continue
        # date line right after the title
        if sec == "intro" and cur["dates"] is None and re.match(r"^\d{1,2}\.\d{1,2}", t):
            cur["dates"] = parse_dates(t, cur["year"])
            t = ""
        kind = "li" if st.startswith("List") else "p"
        m = RATED.match(t) if t else None
        pm = PLAIN.match(t) if t and not m else None

        if sec == "seasons" and t:
            if m and len(m.group("label")) < 40:
                lab = m.group("label").strip()
                lab = re.sub(r"\s*/\s*", " / ", lab)
                entry = {"label": lab, "score": score(m.group("score")), "text": []}
                if m.group("rest").strip():
                    entry["text"].append({"k": "p", "x": m.group("rest").strip()})
                cur["seasons"].append(entry)
                target = entry["text"]
            elif pm and len(t) < 50 and target is not None:
                target.append({"k": "h", "x": pm.group("label").strip()})
                if pm.group("rest").strip():
                    target.append({"k": "p", "x": pm.group("rest").strip()})
            elif target is not None:
                target.append({"k": kind, "x": t})
            else:
                cur["intro"].append({"k": kind, "x": t})
        elif sec == "characters" and t:
            lab = (m.group("label").strip() if m else (pm.group("label").strip() if pm and (len(t) < 50 or pm.group("label").strip().lower() == "overall") else None))
            low = (lab or "").lower()
            if lab and low.startswith("overall") and char:
                if m:
                    char["overall"] = score(m.group("score"))
                rest = (m or pm).group("rest").strip()
                if rest:
                    char["text"].append({"k": "p", "x": rest})
                target = char["text"]
            elif lab and low.startswith("season") and char:
                n = re.search(r"\d+", lab)
                if n:
                    last_season_no = int(n.group())
                else:
                    last_season_no += 1
                se = {"label": f"Season {last_season_no}", "score": score(m.group("score")) if m else None, "text": []}
                rest = (m or pm).group("rest").strip()
                if rest:
                    se["text"].append({"k": "p", "x": rest})
                char["seasons"].append(se)
                target = se["text"]
            elif lab and (m or (pm and not pm.group("rest").strip())):
                char = {"name": lab, "overall": score(m.group("score")) if m else None,
                        "seasons": [], "text": [], "imageD": None}
                cur["characters"].append(char)
                last_season_no = 0
                rest = (m or pm).group("rest").strip()
                if rest:
                    char["text"].append({"k": "p", "x": rest})
                target = char["text"]
            elif target is not None:
                target.append({"k": kind, "x": t})
        elif sec == "story" and t:
            if pm and re.fullmatch(r"season\s*\d+", pm.group("label").strip().lower()) and not pm.group("rest").strip():
                story_group = {"season": pm.group("label").strip(), "items": [], "text": []}
                cur["story"].append(story_group)
                target = story_group["text"]
            elif m and story_group is not None:
                it = {"title": m.group("label").strip(), "score": score(m.group("score")), "text": []}
                if m.group("rest").strip():
                    it["text"].append({"k": "p", "x": m.group("rest").strip()})
                story_group["items"].append(it)
                target = it["text"]
            elif target is not None:
                target.append({"k": kind, "x": t})
        elif t and m and re.match(r"(?i)season\s*\d", m.group("label").strip()) and sec != "intro":
            entry = {"label": m.group("label").strip(), "score": score(m.group("score")), "text": []}
            if m.group("rest").strip():
                entry["text"].append({"k": "p", "x": m.group("rest").strip()})
            cur["seasons"].append(entry)
            target = entry["text"]
        elif t:
            if target is None:
                target = cur["thoughts"]
            if sec == "intro":
                cur["intro"].append({"k": kind, "x": t})
            else:
                target.append({"k": kind, "x": t})

        for b in imgs:
            if sec == "intro" and not cur["posterD"]:
                cur["posterD"] = save_img(b, "poster")
            elif sec == "characters" and char and not char["imageD"]:
                char["imageD"] = save_img(b, "portrait")
            else:
                h = save_img(b, "gallery")
                if h not in cur["gallery"]:
                    cur["gallery"].append(h)

json.dump(reviews, open("build/data_docx.json", "w"), ensure_ascii=False, indent=1)
for r in reviews:
    nchar_img = sum(1 for c in r["characters"] if c["imageD"])
    print(f"{r['doc'][:14]:14} {r['status']:9} {str(r['year']):5} {r['title'][:30]:30} ov={r['overall']} "
          f"dates={r['dates']['raw'] if r['dates'] else None!s:22} seas={len(r['seasons'])} chars={len(r['characters'])}/{nchar_img}img "
          f"story={sum(len(g['items']) for g in r['story'])} thoughts={len(r['thoughts'])} gal={len(r['gallery'])} poster={'Y' if r['posterD'] else '-'}")
