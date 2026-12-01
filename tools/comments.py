"""Read Excel threaded comments (with replies and dates), falling back to legacy notes."""
import zipfile, re, posixpath
import xml.etree.ElementTree as ET

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "p": "http://schemas.openxmlformats.org/package/2006/relationships",
      "tc": "http://schemas.microsoft.com/office/spreadsheetml/2018/threadedcomments"}
LEGACY_HDR = re.compile(r"^\[Threaded comment\].*?Comment:\s*", re.S)


def _rels(z, path):
    d, b = posixpath.split(path)
    rp = posixpath.join(d, "_rels", b + ".rels")
    if rp not in z.namelist():
        return {}
    out = {}
    for r in ET.fromstring(z.read(rp)).findall("p:Relationship", NS):
        out[r.get("Id")] = (r.get("Type"), posixpath.normpath(posixpath.join(d, r.get("Target"))))
    return out


def load_comments(fname):
    """{sheet title: {cell ref: {"text": str, "date": "YYYY-MM-DD" | None}}}"""
    out = {}
    with zipfile.ZipFile(fname) as z:
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        wrels = _rels(z, "xl/workbook.xml")
        for sh in wb.find("m:sheets", NS):
            title = sh.get("name")
            path = wrels[sh.get("{%s}id" % NS["r"])][1]
            cells = {}
            for typ, tgt in _rels(z, path).values():
                if typ.endswith("/threadedComment") and tgt in z.namelist():
                    root = ET.fromstring(z.read(tgt))
                    byid = {}
                    for c in root.findall("tc:threadedComment", NS):
                        t = c.find("tc:text", NS)
                        txt = (t.text or "").strip() if t is not None else ""
                        ent = {"ref": c.get("ref"), "text": txt, "date": (c.get("dT") or "")[:10] or None,
                               "parent": c.get("parentId"), "id": c.get("id")}
                        byid[ent["id"]] = ent
                    for ent in byid.values():
                        if ent["parent"]:
                            continue
                        replies = [e["text"] for e in byid.values() if e["parent"] == ent["id"] and e["text"]]
                        text = "\n\n".join([ent["text"]] + replies).strip()
                        if text:
                            cells[ent["ref"]] = {"text": text, "date": ent["date"]}
            for typ, tgt in _rels(z, path).values():  # legacy notes not covered by a thread
                if typ.endswith("/comments") and tgt in z.namelist():
                    root = ET.fromstring(z.read(tgt))
                    for c in root.findall("m:commentList/m:comment", NS):
                        ref = c.get("ref")
                        if ref in cells:
                            continue
                        txt = "".join(t.text or "" for t in c.iter("{%s}t" % NS["m"]))
                        txt = LEGACY_HDR.sub("", txt).strip()
                        if txt and not txt.startswith("[Threaded comment]"):
                            cells[ref] = {"text": txt, "date": None}
            if cells:
                out[title] = cells
    return out


if __name__ == "__main__":
    import glob, collections
    tot = 0; dates = collections.Counter(); lens = []
    for f in sorted(glob.glob("input/*.xlsx")):
        c = load_comments(f)
        n = sum(len(v) for v in c.values()); tot += n
        for v in c.values():
            for e in v.values():
                dates[(e["date"] or "none")[:4]] += 1; lens.append(len(e["text"]))
        print(f.split("/")[-1], n)
    print("total", tot, "years", dict(dates), "avg len", sum(lens) // max(1, len(lens)), "max", max(lens))
    c = load_comments("input/The_TV_List.xlsx")
    for k in list(c["Whedon-verse"])[:4]:
        print(k, c["Whedon-verse"][k])
