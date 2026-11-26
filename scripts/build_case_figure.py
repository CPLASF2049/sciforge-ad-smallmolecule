"""Draw the recorded research hand-offs without reproducing product test logs.
The diagram follows research steps; detailed event and permission evidence is in the source note.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math, html

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'images'
ASSETS.mkdir(exist_ok=True)
W, H = 1800, 1360
im = Image.new('RGB', (W, H), '#ffffff')
d = ImageDraw.Draw(im)
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', '<rect width="100%" height="100%" fill="white"/>']
FONT = Path('C:/Windows/Fonts/msyh.ttc')
BOLD = Path('C:/Windows/Fonts/msyhbd.ttc')

def font(size, bold=False):
    return ImageFont.truetype(str(BOLD if bold else FONT), size)

def text(x, y, value, size=28, color='#25344a', bold=False, anchor='mm'):
    d.text((x, y), value, font=font(size, bold), fill=color, anchor=anchor)
    align = {'mm': 'middle', 'lm': 'start', 'rm': 'end'}[anchor]
    svg.append(f'<text x="{x}" y="{y}" text-anchor="{align}" dominant-baseline="central" font-family="Microsoft YaHei, Noto Sans CJK SC, sans-serif" font-size="{size}" font-weight="{700 if bold else 400}" fill="{color}">{html.escape(value)}</text>')

def box(bounds, fill, outline=None, radius=16):
    d.rounded_rectangle(bounds, radius=radius, fill=fill, outline=outline, width=2)
    x0, y0, x1, y1 = bounds
    svg.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="{radius}" fill="{fill}" stroke="{outline or "none"}" stroke-width="2"/>')

def line(x0, y0, x1, y1, color, width=4, dashed=False):
    if dashed:
        length = math.hypot(x1-x0, y1-y0)
        ux, uy = (x1-x0)/length, (y1-y0)/length
        for pos in range(0, int(length), 22):
            end = min(pos+12, length)
            d.line((x0+pos*ux, y0+pos*uy, x0+end*ux, y0+end*uy), fill=color, width=width)
    else:
        d.line((x0, y0, x1, y1), fill=color, width=width)
    svg.append(f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="{color}" stroke-width="{width}"'+(' stroke-dasharray="12 10"' if dashed else '')+'/>')

def arrow(x0, y, x1, color, dashed=False):
    line(x0, y, x1, y, color, 5, dashed)
    sign = 1 if x1>x0 else -1
    points = [(x1,y), (x1-sign*20,y-11), (x1-sign*20,y+11)]
    d.polygon(points, fill=color)
    svg.append('<polygon points="'+' '.join(f'{x},{yy}' for x,yy in points)+f'" fill="{color}"/>')

BLUE, TEAL, AMBER = '#3267c8', '#0b8075', '#aa681c'
INK, GRAY = '#23334c', '#63748a'
text(65, 62, '从靶点到候选：A、B 如何分工与交接', 47, INK, True, 'lm')
text(65, 119, '研究请求 → 分工执行 → 结果回传与检查', 29, GRAY, False, 'lm')
A, B = 540, 1300
box((270,160,810,265), '#eaf1ff', '#b8caed')
box((1030,160,1570,265), '#e9f6f2', '#b7dacf')
text(A, 197, 'A｜文献与类似物', 33, BLUE, True)
text(A, 239, '筛查证据 · 生成结构 · 复算模型结果', 24, BLUE)
text(B, 197, 'B｜模型与候选检查', 33, TEAL, True)
text(B, 239, '构建模型 · 检查来源 · 汇总意见', 24, TEAL)
for x in [A, B]:
    line(x, 285, x, 1155, '#cbd5e1', 3, True)

rows = [
    {'y':295, 'n':'01', 'stage':'靶点筛查', 'start':B, 'end':A, 'dashed':True,
     'request':'B → A：请筛查靶点证据', 'action':'A 整理文献与靶点依据', 'detail':'提出候选，供 B 选择建模方向',
     'response':'A → B：靶点清单与文献依据'},
    {'y':515, 'n':'02', 'stage':'模型构建', 'start':A, 'end':B, 'dashed':False,
     'request':'A → B：请构建活性与药代、毒性模型', 'action':'B 整理数据并建模', 'detail':'按化学骨架划分数据',
     'response':'B → A：模型与测试结果，供 A 复算'},
    {'y':735, 'n':'03', 'stage':'候选比较', 'start':B, 'end':A, 'dashed':True,
     'request':'B → A：请生成并比较类似物', 'action':'A 按规则生成并评分', 'detail':'保留来源与结构改动',
     'response':'A → B：候选结构、评分与来源'},
    {'y':955, 'n':'04', 'stage':'交叉核对', 'start':A, 'end':B, 'dashed':False,
     'request':'A → B：请汇总模型与候选的检查结果', 'action':'B 汇总检查意见', 'detail':'A 查模型，B 查候选',
     'response':'B → A：检查意见与下一步问题'},
]
for r in rows:
    y = r['y']
    box((55,y+32,220,y+146), '#f1f4f8')
    text(137,y+70,r['n'],30,INK,True)
    text(137,y+115,r['stage'],25,GRAY)
    color = AMBER if r['dashed'] else BLUE
    text(920,y+10,r['request'],28,color,True)
    arrow(r['start'],y+43,r['end'],color,r['dashed'])
    x = r['end']
    fill, border = ('#f1f5ff','#b8caed') if x==A else ('#eef8f4','#b7dacf')
    box((x-265,y+65,x+265,y+139),fill,border,12)
    text(x,y+90,r['action'],28,INK,True)
    text(x,y+122,r['detail'],23,GRAY)
    text(920,y+171,r['response'],26,TEAL)
    arrow(r['end'],y+203,r['start'],TEAL)

box((55,1200,1745,1325),'#f7f9fc','#d6dee9',14)
arrow(105,1234,205,AMBER,True)
text(230,1234,'B 提出请求',24,GRAY,False,'lm')
arrow(625,1234,725,BLUE)
text(750,1234,'A 安排任务',24,GRAY,False,'lm')
arrow(1160,1234,1260,TEAL)
text(1285,1234,'结果交接',24,GRAY,False,'lm')
text(900,1292,'B 的请求通过评论提出，平台任务由 A 侧统一创建；图示按研究步骤组织。',25,GRAY)
svg.append('</svg>')
im.save(ASSETS/'01_任务派发与交付交互图.png', dpi=(180,180))
(ASSETS/'01_任务派发与交付交互图.svg').write_text('\n'.join(svg),encoding='utf-8')
print(f'Rendered {W} x {H} interaction diagram (PNG and SVG).')
