"""Renders the sample sheet: proof.py <folder with the fonts> <out.png> [Compact|Fude|Comic]"""
import sys, uharfbuzz as hb
from PIL import Image, ImageDraw, ImageFont
S = 3
class Font:
    def __init__(s, path):
        s.path = path; s.face = hb.Face(hb.Blob.from_file_path(path)); s.f = hb.Font(s.face); s.upm = s.face.upem
        cap = ImageFont.truetype(path, 1000).getbbox("H", anchor="ls"); s.cap = -cap[1]/1000
    def draw(s, im, text, cx, y, cap, center=True):
        size = cap/s.cap; k = size/s.upm
        b = hb.Buffer(); b.add_str(text); b.guess_segment_properties(); hb.shape(s.f, b)
        w = sum(p.x_advance for p in b.glyph_positions)*k; x = cx-w/2 if center else cx
        d = ImageDraw.Draw(im)
        for i, p in zip(b.glyph_infos, b.glyph_positions):
            rings = []; cur = []
            def mv(px, py, _): rings.append([(px, py)])
            def ln(px, py, _): rings[-1].append((px, py))
            def qd(cx_, cy_, px, py, _):
                a = rings[-1][-1]; rings[-1] += [((1-t)**2*a[0]+2*t*(1-t)*cx_+t*t*px, (1-t)**2*a[1]+2*t*(1-t)*cy_+t*t*py) for t in (.2, .4, .6, .8, 1)]
            def cb(a1, b1, a2, b2, px, py, _):
                a = rings[-1][-1]; rings[-1] += [tuple((1-t)**3*a[j]+3*t*(1-t)**2*(a1, b1)[j]+3*t*t*(1-t)*(a2, b2)[j]+t**3*(px, py)[j] for j in (0, 1)) for t in (.15, .3, .45, .6, .75, .9, 1)]
            df = hb.DrawFuncs(); df.set_move_to_func(mv); df.set_line_to_func(ln); df.set_quadratic_to_func(qd); df.set_cubic_to_func(cb); df.set_close_path_func(lambda _: None)
            s.f.draw_glyph(i.codepoint, df, None)
            area = lambda r: sum(a[0]*c[1]-c[0]*a[1] for a, c in zip(r, r[1:]+r[:1]))
            big = max((area(r) for r in rings), key=abs, default=0)
            for r in sorted(rings, key=lambda r: -abs(area(r))):
                d.polygon([(x+(p.x_offset+q[0])*k, y-(p.y_offset+q[1])*k) for q in r], fill="black" if area(r)*big > 0 else "white")
            x += p.x_advance*k
regular, italic, bold, bold_italic = (Font(f"{sys.argv[1]}/{'WalrusComic' if sys.argv[3:] == ['Comic'] else 'WalrusManga'+''.join(sys.argv[3:])}-{s}.ttf") for s in ("Regular", "Italic", "Bold", "BoldItalic"))
BALLOONS = [(regular, ["WAIT...", "I KNOW THAT", "VOICE! YOU'RE", "SUPPOSED TO", "BE DEAD?!"]), (italic, ["IF I'M RIGHT,", "THE WHOLE CITY", "WILL BE GONE", "BY MIDNIGHT."]),
            (bold, ["NOOOO!", "GET BACK", "HERE!!"]), (regular, ["¿QUÉ HACES", "AQUÍ, NIÑO?", "¡CORRE!"]), (regular, ["ПОДОЖДИ...", "Я ЗНАЮ ЭТОТ", "ГОЛОС! ТЫ ЖЕ", "ДОЛЖЕН БЫТЬ", "МЁРТВ?!"]),
            (regular, ["ȘI ACUM? ÎNȚELEGI", "CE-AI FĂCUT?", "ŻÓŁĆ, ŐRÜLT,", "ČÍŽEK, GRÖẞE"])]
ROWS = ["ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz", "АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ", "ЄҐЂЋЉЊЏ", "ÀÁÂÃÄÅÆÇÈÉÊËŒØÐÞẞĐŁŐŰȘȚĂĞĄĘŻŮĪ", "0123456789 .,:;!?¿¡'\"-–—…()[]«»“”", "/&*+=<>_|~•·°#%$£€¥@♥♪‼⁉"]
STYLES = ["ITALIC: THE QUICK BROWN FOX 0123 ЖЩЮ", "BOLD: THE QUICK BROWN FOX 0123 ЖЩЮ", "BOLD ITALIC: THE QUICK BROWN FOX 0123 ЖЩЮ"]
W, H = 400, 270; im = Image.new("RGB", (W*3*S, (H*2+(len(ROWS)+2)*62+140)*S), "white"); d = ImageDraw.Draw(im)
for i, (f, lines) in enumerate(BALLOONS):
    x, y = i % 3*W*S, i//3*H*S
    d.ellipse((x+15*S, y+14*S, x+(W-15)*S, y+(H-6)*S), outline="black", width=3*S)
    for n, l in enumerate(lines): f.draw(im, l, x+W/2*S, y+(H/2+14+(n-(len(lines)-1)/2)*31)*S, 21*S)
for n, l in enumerate(ROWS + STYLES):
    f = [italic, bold, bold_italic][n-len(ROWS)] if n >= len(ROWS) else regular
    f.draw(im, l, 25*S, (2*H+70+n*62)*S, 34*S, False)
im.resize((im.width//2, im.height//2), Image.LANCZOS).save(sys.argv[2])
