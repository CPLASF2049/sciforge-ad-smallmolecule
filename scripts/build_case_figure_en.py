"""English hand-off diagram for the paper appendix.

Layout changes over the first version:
  * no in-figure title or subtitle -- the LaTeX caption carries that text, so the
    figure now starts directly with the two role boxes;
  * the stage chips size themselves to their label (and shrink the label font if
    needed), so words such as "Candidate comparison" stay inside the box;
  * sans-serif is Arial (Helvetica metrics), matching the paper's Helvetica-ratio
    sans face.
The diagram follows research steps; event and permission evidence stays in the
source note.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math, html

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'images'
ASSETS.mkdir(exist_ok=True)

W = 1800
OFFSET = 0             # coordinates below already exclude the old header band
H = 1240
FONT = Path('C:/Windows/Fonts/arial.ttf')
BOLD = Path('C:/Windows/Fonts/arialbd.ttf')

im = Image.new('RGB', (W, H), '#ffffff')
d = ImageDraw.Draw(im)
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
       '<rect width="100%" height="100%" fill="white"/>']


def font(size, bold=False):
    return ImageFont.truetype(str(BOLD if bold else FONT), size)


def text(x, y, value, size=28, color='#25344a', bold=False, anchor='mm'):
    y += OFFSET
    d.text((x, y), value, font=font(size, bold), fill=color, anchor=anchor)
    align = {'mm': 'middle', 'lm': 'start', 'rm': 'end'}[anchor]
    svg.append(f'<text x="{x}" y="{y}" text-anchor="{align}" dominant-baseline="central" '
               f'font-family="Arial, Helvetica, sans-serif" font-size="{size}" '
               f'font-weight="{700 if bold else 400}" fill="{color}">{html.escape(value)}</text>')


def box(bounds, fill, outline=None, radius=16):
    x0, y0, x1, y1 = bounds
    y0 += OFFSET
    y1 += OFFSET
    d.rounded_rectangle((x0, y0, x1, y1), radius=radius, fill=fill, outline=outline, width=2)
    svg.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="{radius}" '
               f'fill="{fill}" stroke="{outline or "none"}" stroke-width="2"/>')


def line(x0, y0, x1, y1, color, width=4, dashed=False):
    y0 += OFFSET
    y1 += OFFSET
    if dashed:
        length = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / length, (y1 - y0) / length
        for pos in range(0, int(length), 22):
            end = min(pos + 12, length)
            d.line((x0 + pos * ux, y0 + pos * uy, x0 + end * ux, y0 + end * uy), fill=color, width=width)
    else:
        d.line((x0, y0, x1, y1), fill=color, width=width)
    svg.append(f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="{color}" '
               f'stroke-width="{width}"' + (' stroke-dasharray="12 10"' if dashed else '') + '/>')


def arrow(x0, y, x1, color, dashed=False):
    line(x0, y, x1, y, color, 5, dashed)
    sign = 1 if x1 > x0 else -1
    points = [(x1, y + OFFSET), (x1 - sign * 20, y + OFFSET - 11), (x1 - sign * 20, y + OFFSET + 11)]
    d.polygon(points, fill=color)
    svg.append('<polygon points="' + ' '.join(f'{x},{yy}' for x, yy in points) + f'" fill="{color}"/>')


BLUE, TEAL, AMBER = '#3267c8', '#0b8075', '#aa681c'
INK, GRAY = '#23334c', '#63748a'

A, B = 540, 1300
box((270, 40, 810, 145), '#eaf1ff', '#b8caed')
box((1030, 40, 1570, 145), '#e9f6f2', '#b7dacf')
text(A, 77, 'A | Literature and analogues', 33, BLUE, True)
text(A, 119, 'Screen evidence · Generate · Recompute', 23, BLUE)
text(B, 77, 'B | Models and candidate review', 33, TEAL, True)
text(B, 119, 'Build models · Check provenance · Review', 23, TEAL)
for x in [A, B]:
    line(x, 165, x, 1035, '#cbd5e1', 3, True)

rows = [
    {'y': 175, 'n': '01', 'stage': 'Target screening', 'start': B, 'end': A, 'dashed': True,
     'request': 'B → A: please screen the target evidence',
     'action': 'A assembles literature and target basis',
     'detail': 'Proposes candidates for B to choose from',
     'response': 'A → B: target list with literature basis'},
    {'y': 395, 'n': '02', 'stage': 'Modelling', 'start': A, 'end': B, 'dashed': False,
     'request': 'A → B: please build activity and ADMET models',
     'action': 'B prepares the data and trains models',
     'detail': 'Scaffold-based split of both targets',
     'response': 'B → A: models and test results, for A to recompute'},
    {'y': 615, 'n': '03', 'stage': 'Candidate comparison', 'start': B, 'end': A, 'dashed': True,
     'request': 'B → A: please generate and rank analogues',
     'action': 'A generates and scores by rule',
     'detail': 'Keeps provenance and structural edits',
     'response': 'A → B: candidate structures, scores and provenance'},
    {'y': 835, 'n': '04', 'stage': 'Cross-review', 'start': A, 'end': B, 'dashed': False,
     'request': 'A → B: please consolidate the review',
     'action': 'B consolidates the review',
     'detail': 'A checks the models, B checks the candidates',
     'response': 'B → A: review notes and open questions'},
]

# Stage markers as small circular badges: the number sits in a ring, the stage
# name goes underneath without a box, so the left rail stays light.
RAIL_CX = 154
BADGE_R = 34
LABEL_SIZE = 20
widest = max(font(LABEL_SIZE).getlength(r['stage']) for r in rows)
assert RAIL_CX - widest / 2 >= 30 and RAIL_CX + widest / 2 <= 268, 'stage label would collide with the A column'

for r in rows:
    y = r['y']
    badge_cy = y + 66
    d.ellipse((RAIL_CX - BADGE_R, badge_cy - BADGE_R,
               RAIL_CX + BADGE_R, badge_cy + BADGE_R),
              fill='#eef2f8', outline='#c7d2e2', width=2)
    svg.append(f'<circle cx="{RAIL_CX}" cy="{badge_cy}" r="{BADGE_R}" '
               f'fill="#eef2f8" stroke="#c7d2e2" stroke-width="2"/>')
    text(RAIL_CX, badge_cy, r['n'], 26, INK, True)
    text(RAIL_CX, y + 122, r['stage'], LABEL_SIZE, GRAY)

    color = AMBER if r['dashed'] else BLUE
    text(900, y + 10, r['request'], 26, color, True)
    arrow(r['start'], y + 43, r['end'], color, r['dashed'])
    x = r['end']
    fill, border = ('#f1f5ff', '#b8caed') if x == A else ('#eef8f4', '#b7dacf')
    box((x - 265, y + 65, x + 265, y + 139), fill, border, 12)
    text(x, y + 90, r['action'], 26, INK, True)
    text(x, y + 122, r['detail'], 22, GRAY)
    text(900, y + 171, r['response'], 25, TEAL)
    arrow(r['end'], y + 203, r['start'], TEAL)

box((55, 1080, 1745, 1205), '#f7f9fc', '#d6dee9', 14)
arrow(105, 1114, 205, AMBER, True)
text(230, 1114, 'B requests (in a comment)', 23, GRAY, False, 'lm')
arrow(625, 1114, 725, BLUE)
text(750, 1114, 'A creates the task', 23, GRAY, False, 'lm')
arrow(1160, 1114, 1260, TEAL)
text(1285, 1114, 'Hand-back of results', 23, GRAY, False, 'lm')
text(900, 1172, "B's requests were raised in comments; formal tasks were created on A's side. "
                'The diagram follows research steps, not event timing.', 23, GRAY)

svg.append('</svg>')
im.save(ASSETS / '01_handoff_en.png', dpi=(180, 180))
(ASSETS / '01_handoff_en.svg').write_text('\n'.join(svg), encoding='utf-8')
print(f'Rendered {W} x {H} hand-off diagram without in-figure title (PNG and SVG).')
