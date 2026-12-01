"""Assemble index.html from src/template.html + build/seed.json + build/images.json."""
import hashlib
seed = open("build/seed.json", encoding="utf8").read()
imgs = open("build/images.json", encoding="utf8").read()
ver = hashlib.md5(seed.encode()).hexdigest()[:10]
safe = lambda t: t.replace("</", "<\\/")
h = open("src/template.html", encoding="utf8").read()
h = h.replace("__SEED_VERSION__", ver).replace("__SEED__", safe(seed)).replace("__IMAGES__", safe(imgs))
open("index.html", "w", encoding="utf8").write(h)
print(len(h) // 1024, "KB -> index.html")
