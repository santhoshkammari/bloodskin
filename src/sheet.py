"""Contact sheet: python sheet.py out.png size file.svg ..."""
import subprocess, sys, math, io
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw


def shot(path, px):
    return Image.open(io.BytesIO(subprocess.run(["rsvg-convert", "-w", str(px), "-h", str(px), path], capture_output=True, check=True).stdout)).convert("RGBA")


def sheet(out, px, files, cols=12, back="#1c1c1f", label=True):
    pad, text = max(8, px // 8), 14 if label else 0
    rows = math.ceil(len(files) / cols)
    im = Image.new("RGB", (cols * (px + pad) + pad, rows * (px + pad + text) + pad), back)
    pen = ImageDraw.Draw(im)
    with ThreadPoolExecutor(8) as pool:
        for i, s in enumerate(pool.map(lambda f: shot(f, px), files)):
            x, y = pad + i % cols * (px + pad), pad + i // cols * (px + pad + text)
            im.paste(s, (x, y), s)
            if label:
                pen.text((x, y + px + 1), Path(files[i]).stem[:int(px / 6)], fill="#aaa")
    im.save(out)


if __name__ == "__main__":
    sheet(sys.argv[1], int(sys.argv[2]), sys.argv[3:])
