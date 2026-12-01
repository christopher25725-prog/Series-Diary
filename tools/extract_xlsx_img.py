import io, os, hashlib
from PIL import Image
IMG = "build/img/"
os.makedirs(IMG, exist_ok=True)

def save_img(data, kind):
    h = hashlib.md5(data).hexdigest()[:12]
    path = IMG + h + ".jpg"
    if not os.path.exists(path):
        im = Image.open(io.BytesIO(data))
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (20, 24, 28))
            bg.paste(im, mask=im.split()[-1])
            im = bg
        im = im.convert("RGB")
        maxw = {"poster": 360, "cast": 640, "portrait": 260, "gallery": 640}[kind]
        if im.width > maxw:
            im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
        im.save(path, "JPEG", quality=78, optimize=True)
    return h


