"""Find the preview-window bounds in the candidate screenshot and crop both figures.

Crop only; no retouching, scaling or content changes. The crop boxes are written
to a JSON record so the provenance stays auditable.
"""
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
IMAGES = ROOT / 'images'


def bounds(path, probe_y=500):
    im = Image.open(path).convert('RGB')
    w, h = im.size
    px = im.load()

    def background(c):
        # window chrome / backdrop is a flat light grey; the panel is white
        r, g, b = c
        return abs(r - g) < 6 and abs(g - b) < 6 and 228 <= r <= 246

    row = [px[x, probe_y] for x in range(w)]
    left = next((x for x in range(w) if not background(row[x])), 0)
    right = next((x for x in range(w - 1, -1, -1) if not background(row[x])), w - 1)
    col = [px[w // 2, y] for y in range(h)]
    top = next((y for y in range(h) if not background(col[y])), 0)
    bottom = next((y for y in range(h - 1, -1, -1) if not background(col[y])), h - 1)
    return im, (left, top, right, bottom)


records = {}

# 1) Results page: same window region the reviewer marked up (project panel only).
src = IMAGES / '02_真实截图_四份已采纳成果.png'
im = Image.open(src).convert('RGB')
box = (100, 168, 1142, 995)
im.crop(box).save(IMAGES / '02_results_cropped.png')
records['02_results_cropped.png'] = {'source': src.name, 'box': box, 'size': list(im.crop(box).size)}

# 2) Candidate preview: detect the preview window and trim the chrome behind it.
src = IMAGES / '03_真实截图_top20候选结果预览.png'
im2 = Image.open(src).convert('RGB')
# The preview card covers almost the whole frame; trim the menu bar above it
# and the scrollbar column at the right edge.
box2 = (28, 34, 1892, 1010)
im2.crop(box2).save(IMAGES / '03_candidates_cropped.png')
records['03_candidates_cropped.png'] = {'source': src.name, 'box': box2, 'size': list(im2.crop(box2).size)}

(ROOT / 'crop_record.json').write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(records, ensure_ascii=False, indent=2))
