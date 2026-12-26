"""Builds Walrus Manga from pen paths: build.py <Regular|Italic|Bold|BoldItalic> <out.ttf> [Compact]"""
import sys, math, random
import numpy as np
from shapely.geometry import MultiPoint, Polygon, box
from shapely.ops import unary_union
from shapely import affinity, distance
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

STYLE, OUT, COMPACT = sys.argv[1], sys.argv[2], sys.argv[3:] == ["Compact"]
NAME = "Walrus Manga Compact" if COMPACT else "Walrus Manga"
PS_NAME = f"{NAME.replace(' ', '')}-{STYLE}"
BOLD, ITALIC = STYLE.startswith("Bold"), STYLE.endswith("Italic")
CAP, BASE = 6.25, 38          # skeleton unit, height of the pen center on the baseline
ANGLE = 9*ITALIC + 3*COMPACT
SLANT = math.tan(math.radians(ANGLE))
NIB_W, NIB_H, NIB_ANGLE = (148, 102, 32) if BOLD else (108, 74, 32)
FINE = 1                      # keeps lighter pens equally light in both families
SIDE, WHITE, MIN_GAP, SPACE = 58, 132, 84, 300
ASCENT, DESCENT = 930, -230
if COMPACT:
    FINE = NIB_W
    NIB_W, NIB_H, NIB_ANGLE = (168, 98, 28) if BOLD else (132, 70, 28)
    FINE /= NIB_W
    SIDE, WHITE, MIN_GAP, SPACE = 40, 98, 56, 260
    ASCENT, DESCENT = 850, -210

# Pen paths, 100 = cap height. l: straight strokes, s: smooth stroke, o: smooth closed stroke
G = {
"A": "l 0,0 31,101|l 30,100 55,-1|l 10,31 50,35",
"B": "l 7,100 5,0|s 1,97 26,101 43,88 38,65 10,53|s 10,53 38,53 52,33 41,8 1,0",
"C": "s 49,83 38,99 19,90 5,50 14,8 33,0 52,12",
"D": "l 8,99 6,0|s 1,97 28,97 53,70 50,30 30,6 1,0",
"E": "l 7,98 5,1|l 6,97 46,101|l 6,51 38,55|l 5,1 47,3",
"F": "l 7,98 5,-1|l 6,97 47,101|l 6,49 38,53",
"G": "s 51,86 37,100 17,88 5,46 15,7 34,0 51,10|l 51,8 52,42|l 31,41 60,44",
"H": "l 6,100 5,0|l 52,102 49,-1|l 5,48 51,53",
"I": "l 6,100 5,0",
"I.serif": "l 22,99 20,1|l 3,97 41,101|l 0,0 38,3",
"J": "s 35,99 36,62 34,22 21,1 1,14|l 16,97 52,101",
"K": "l 6,100 5,0|l 48,101 7,41|l 18,53 53,-1",
"L": "l 6,100 5,2|l 5,2 45,4",
"M": "l 1,0 12,100|l 12,99 33,27|l 33,27 58,101|l 58,101 66,-1",
"N": "l 4,0 7,100|l 7,99 47,1|l 47,1 52,102",
"O": "o 34,100 11,82 4,42 17,3 40,4 58,45 52,86",
"P": "l 7,100 5,-1|s 1,97 31,101 49,82 40,56 7,43",
"Q": "o 34,100 11,82 4,42 17,3 40,4 58,45 52,86|l 34,25 62,-9",
"R": "l 7,100 5,-1|s 1,97 30,101 47,83 39,59 7,47|l 21,47 55,-1",
"S": "s 47,87 31,100 11,90 11,69 30,54 46,36 41,9 20,0 0,11",
"T": "l -1,96 55,101|l 28,98 25,-1",
"U": "s 6,101 4,52 8,13 25,0 42,13 50,56 52,102",
"V": "l 1,101 24,0|l 24,0 54,103",
"W": "l 1,101 16,0|l 16,0 37,72|l 37,72 53,0|l 53,0 77,103",
"X": "l 4,101 52,-1|l 53,102 0,-1",
"Y": "l 2,101 27,47|l 55,103 18,-2",
"Z": "l 3,96 50,101|l 50,100 2,1|l 2,1 53,4",
"zero": "o 29,100 9,80 4,42 15,3 34,3 49,45 44,86",
"one": "l 3,79 23,101|l 23,101 21,-1",
"two": "s 4,80 18,100 40,93 40,66 20,28 2,1|l 2,1 49,4",
"three": "s 4,90 24,101 42,87 35,63 15,54|s 15,54 38,52 47,31 34,5 1,7",
"four": "l 34,101 1,32|l 1,32 53,35|l 38,66 35,-1",
"five": "l 11,99 45,101|l 11,99 7,57|s 7,57 30,62 46,42 37,10 1,5",
"six": "s 41,100 17,78 4,38 14,3 34,3 45,28 32,51 7,36",
"seven": "l 2,97 48,101|s 48,101 28,56 15,-1",
"eight": "o 26,55 7,74 14,98 36,98 42,76 26,55 6,32 8,4 32,0 46,23 40,43",
"nine": "s 43,72 30,48 8,55 6,82 24,100 42,87 44,60 34,24 13,-1",
"period": "d 5,3", "comma": "l 9,5 1,-15", "colon": "d 6,62|d 5,8", "semicolon": "d 9,62|l 9,8 1,-14",
"exclam": "t 12,102 5,33|d 3,3", "question": "s 2,82 17,101 39,91 37,68 20,54 18,33|d 17,3",
"quotesingle": "l 6,103 3,80", "quotedbl": "l 6,103 3,80|l 23,104 20,81",
"quoteright": "l 9,104 1,80", "quoteleft": "l 1,104 8,81",
"quotedblright": "l 9,104 1,80|l 26,104 18,80", "quotedblleft": "l 1,104 8,81|l 18,104 25,81",
"hyphen": "l 2,47 29,50", "endash": "l 2,47 47,50", "emdash": "l 2,47 82,50",
"parenleft": "s 24,110 7,78 4,34 17,-10", "parenright": "s 5,110 20,74 18,30 1,-10",
"slash": "l 44,106 1,-8", "plus": "l 2,48 46,51|l 25,73 23,25", "equal": "l 2,60 43,63|l 1,36 42,39",
"bracketleft": "l 6,108 4,-10|l 6,106 26,108|l 4,-9 24,-8", "bracketright": "l 24,108 22,-10|l 4,106 24,108|l 2,-9 22,-8",
"guillemotleft": "l 20,70 3,48|l 3,48 19,24|l 42,70 25,48|l 25,48 41,24", "guillemotright": "l 3,70 20,48|l 20,48 2,24|l 25,70 42,48|l 42,48 24,24",
"less": "l 44,78 3,50|l 3,50 43,22", "greater": "l 3,78 44,50|l 44,50 2,22", "underscore": "l 0,-14 52,-13", "bar": "l 6,108 4,-10",
"asciitilde": "s 1,44 14,56 32,44 47,56", "bullet": "o 11,56 6,50 11,44 17,50", "periodcentered": "d 5,46", "degree": "o 13,101 2,89 12,77 24,89",
"numbersign": "l 24,98 14,2|l 48,98 38,2|l 4,66 60,68|l 0,32 56,34", "percent": "o 14,100 3,84 13,68 25,84|l 60,101 10,-1|o 57,32 46,16 56,0 68,16",
"dollar": "s 44,80 29,91 11,82 12,65 29,52 43,37 38,14 19,8 1,18|l 29,108 23,-9", "sterling": "s 47,86 35,100 21,90 19,60 17,24 3,3|l 3,3 50,4|l 5,48 40,50",
"Euro": "s 58,85 44,99 26,88 14,50 23,9 40,0 57,11|l 1,60 44,62|l 0,38 40,40", "yen": "l 2,101 27,50|l 55,102 27,50|l 27,50 25,-1|l 6,42 48,44|l 5,22 47,24",
"at": "s 50,30 46,66 28,62 24,36 36,26 50,40 60,30 72,46 68,82 44,98 14,80 4,42 18,6 46,-4 66,6",
"heart": "s 32,2 12,34 2,66 14,86 30,72 34,66|s 34,66 44,88 60,82 60,58 46,26 32,2", "note": "l 26,100 24,14|s 26,100 34,80 48,72 44,54|o 14,20 4,12 12,2 24,10",
"asterisk": "l 18,102 16,62|l 1,92 34,72|l 34,94 0,71",
"ampersand": "s 62,1 34,42 13,76 22,100 39,89 32,66 4,36 8,5 34,1 60,40",
"ellipsis": "d 5,3|d 41,4|d 77,3",
"exclamdbl": "t 12,102 5,33|d 3,3|t 48,103 41,34|d 39,4", "uni2049": "t 12,102 5,33|d 3,3|s 42,82 57,101 79,91 77,68 60,54 58,33|d 57,3",
}
# Second versions drawn by hand for the letters that repeat most; the others are warped by wobble()
ALT = {
"A": "l 1,-1 27,102|l 26,100 56,1|l 9,26 50,28",
"E": "l 6,101 6,1|l 5,98 43,99|l 6,46 43,50|l 5,2 49,6",
"G": "s 48,91 31,101 12,81 4,43 18,5 37,1 52,14|l 52,12 50,47|l 35,46 58,45",
"H": "l 5,102 6,-1|l 50,99 51,1|l 5,42 51,49",
"L": "l 4,102 7,1|l 6,3 42,1",
"N": "l 6,-1 5,101|l 5,98 49,3|l 49,0 49,100",
"O": "s 37,99 16,90 4,53 12,10 32,1 53,20 57,60 48,89 31,100",
"R": "l 6,102 6,0|s 0,94 28,101 45,87 41,63 8,42|l 17,44 52,1",
"S": "s 45,92 25,101 8,84 14,64 34,52 47,30 36,5 16,0 1,15",
"T": "l 0,100 54,98|l 25,99 28,0",
"И": "l 5,99 7,0|l 6,3 48,101|l 47,100 48,1",
}
# Compact: blunter, more angular forms of the letters that set its look
if COMPACT:
    G.update({
    "E": "l 5,100 4,1|l 4,97 44,102|l 5,50 37,55|l 4,1 46,5",
    "G": "s 50,88 34,101 14,84 4,44 14,6 34,0 50,12|l 51,10 51,44|l 30,43 60,46",
    "K": "l 6,100 5,0|l 50,102 8,42|l 16,50 56,0",
    "M": "l 2,0 10,101|l 10,99 32,32|l 32,32 57,102|l 57,101 64,-1",
    "R": "l 7,100 5,-1|s 1,96 32,101 46,86 38,62 8,46|l 18,48 56,0",
    "S": "s 46,90 30,101 12,88 14,68 40,46 44,22 28,1 0,9",
    "W": "l 2,101 15,0|l 15,0 37,68|l 37,68 52,0|l 52,0 78,103",
    "Y": "l 1,101 28,46|l 56,103 16,-2",
    })
    ALT.update({
    "E": "l 6,102 6,0|l 4,99 46,101|l 6,45 40,51|l 5,2 44,4",
    "G": "s 47,92 29,101 10,78 4,40 18,4 37,1 51,15|l 51,13 50,48|l 34,46 59,47",
    "K": "l 5,102 7,-1|l 47,100 8,47|l 19,55 52,1",
    "M": "l 0,0 11,100|l 11,99 35,28|l 35,28 56,101|l 55,100 66,1",
    "R": "l 6,102 6,0|s 0,94 30,102 44,80 34,57 8,42|l 15,45 53,1",
    "S": "s 44,94 24,100 9,80 18,62 40,44 45,22 26,0 0,12",
    "W": "l 0,99 18,1|l 18,1 39,72|l 39,72 55,1|l 55,1 76,102",
    "Y": "l 3,100 26,43|l 54,102 20,-1",
    })
MARKS = {"acute": "l 12,136 0,117", "grave": "l 0,136 11,118", "circumflex": "l 0,119 17,141|l 17,141 33,119",
"tilde": "s 0,120 9,130 19,122 30,131", "dieresis": "d 0,127|d 27,128", "caron": "l 0,141 16,119|l 16,119 33,142",
"ring": "o 11,143 -2,130 11,117 24,130", "cedilla": "s 8,-6 14,-17 0,-24", "ogonek": "s 8,-4 0,-16 13,-22",
"dot": "d 0,125", "breve": "s 0,139 5,124 16,118 28,124 34,140", "double": "l 11,136 2,118|l 38,136 29,118", "macron": "l 0,125 26,127", "comma": "l 9,-14 3,-28"}
ACCENTED = {"acute": "ÁÉÍÓÚÝĆŃŚŹĹŔЌЃ", "grave": "ÀÈÌÒÙ", "circumflex": "ÂÊÎÔÛ", "tilde": "ÃÑÕ", "dieresis": "ÄËÏÖÜŸЁЇ",
"caron": "ČĎĚŇŘŠŤŽĽǦ", "ring": "ÅŮ", "cedilla": "ÇŞŢĢĶĻŅ", "ogonek": "ĄĘĮŲ", "dot": "ŻİĖĠ", "breve": "ĂĞŬЙЎ", "double": "ŐŰ", "macron": "ĀĒĪŌŪ", "comma": "ȘȚ"}
PUNCT = {"period": ".", "comma": ",", "colon": ":", "semicolon": ";", "exclam": "!", "question": "?", "quotesingle": "'",
"quotedbl": '"', "quoteright": "’", "quoteleft": "‘", "quotedblright": "”", "quotedblleft": "“", "hyphen": "-", "endash": "–",
"emdash": "—", "parenleft": "(", "parenright": ")", "slash": "/", "plus": "+", "equal": "=", "asterisk": "*", "ampersand": "&",
"ellipsis": "…", "bracketleft": "[", "bracketright": "]", "guillemotleft": "«", "guillemotright": "»", "less": "<", "greater": ">",
"underscore": "_", "bar": "|", "asciitilde": "~", "bullet": "•", "periodcentered": "·", "degree": "°", "numbersign": "#", "percent": "%",
"dollar": "$", "sterling": "£", "Euro": "€", "yen": "¥", "at": "@", "heart": "♥", "note": "♪",
"exclamdbl": "‼", "uni2049": "⁉"}
# Further letters by code point: Latin, then Cyrillic
EXTRA = {
"Æ": "l 0,0 38,101|l 38,100 40,1|l 12,33 40,35|l 38,98 74,101|l 39,52 66,55|l 40,1 76,3",
"Œ": "s 40,99 30,100 9,82 4,42 15,4 34,1 40,3|l 40,99 40,1|l 40,98 74,101|l 40,52 66,55|l 40,1 76,3",
"Ø": "o 34,100 11,82 4,42 17,3 40,4 58,45 52,86|l 60,106 2,-6", "ẞ": "l 6,0 7,72|s 7,72 14,96 32,100 46,92|l 46,92 28,60|s 28,60 48,46 48,14 32,0 18,6",
"Ð": "l 8,99 6,0|s 1,97 28,97 53,70 50,30 30,6 1,0|l -8,50 28,52", "Þ": "l 7,101 5,-1|s 7,78 32,80 48,64 40,40 6,28",
"Б": "l 7,98 5,1|l 6,98 44,101|s 6,55 32,56 48,36 38,8 1,0", "Г": "l 7,98 5,-1|l 6,97 45,101",
"Д": "s 18,99 17,50 6,6|l 18,98 46,101|l 46,101 45,5|l -2,4 58,6|l -1,5 -3,-18|l 57,6 55,-17", "Ж": "l 38,101 36,-1|l 4,100 36,50|l 36,52 0,-1|l 72,102 37,50|l 37,52 75,0",
"З": "s 3,88 20,101 40,88 34,63 14,54|s 14,54 39,52 47,30 33,3 0,10", "И": "l 6,101 5,1|l 5,1 47,99|l 48,102 46,-1",
"Л": "s 18,99 17,50 12,14 -1,2|l 18,98 47,101|l 47,101 46,-1", "П": "l 6,98 5,-1|l 6,97 48,101|l 48,101 46,-1",
"Ф": "l 38,108 34,-7|o 36,84 10,74 4,48 14,24 36,18 60,28 68,54 58,78", "Ц": "l 6,101 5,3|l 46,101 45,4|l 5,3 56,5|l 56,5 53,-18",
"Ч": "s 5,101 4,68 14,49 44,54|l 47,102 45,-1", "Ш": "l 6,101 5,2|l 36,101 35,3|l 67,102 65,3|l 5,2 65,4", "Щ": "l 6,101 5,2|l 36,101 35,3|l 67,102 65,3|l 5,2 76,5|l 76,5 73,-18",
"Ъ": "l 0,97 18,100|l 18,100 16,1|s 17,55 42,54 56,32 44,6 14,0", "Ы": "l 6,101 5,1|s 5,55 28,54 42,32 32,6 3,0|l 62,102 60,-1", "Ь": "l 6,101 5,1|s 5,55 30,54 46,32 35,6 2,0",
"Э": "s 3,86 20,100 40,88 49,48 38,8 18,0 0,13|l 18,50 48,52", "Ю": "l 6,101 5,-1|l 5,50 26,51|o 52,100 33,82 26,42 38,3 58,4 74,45 69,86", "Я": "l 46,100 44,-1|s 50,99 22,101 4,82 12,58 45,48|l 28,50 0,-1",
"Є": "s 50,84 38,99 19,90 5,50 14,8 33,0 52,12|l 6,50 36,52", "Ґ": "l 7,98 5,-1|l 6,97 45,99|l 45,99 47,118",
"Ђ": "l -1,97 44,100|l 17,98 15,-1|s 16,49 36,58 50,42 46,14 29,-4", "Ћ": "l -1,97 44,100|l 17,98 15,-1|s 16,49 36,58 49,42 48,-1",
"Љ": "s 18,99 17,50 12,14 -1,2|l 18,98 43,101|l 43,101 42,1|s 42,55 63,54 77,32 67,6 40,0", "Њ": "l 6,100 5,0|l 40,101 39,1|l 5,50 40,53|s 39,54 60,53 74,32 64,6 37,0",
"Џ": "l 6,101 5,3|l 46,101 45,4|l 5,3 45,5|l 26,4 24,-18",
}
SAME = dict(zip("АВЕКМНОРСТУХІЈЅ", "ABEKMHOPCTYXIJS"))
DIGITS = "zero one two three four five six seven eight nine".split()
SYMBOLS = set(PUNCT) | set(DIGITS)

def spline(p, closed):
    """Centripetal Catmull-Rom through the points."""
    p = [np.array(q, float) for q in p]
    p = [p[-1]] + p + [p[0], p[1]] if closed else [2*p[0]-p[1]] + p + [2*p[-1]-p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        t = [0]
        for u, v in ((a, b), (b, c), (c, d)): t.append(t[-1] + max(np.linalg.norm(v-u), 1e-6)**.5)
        for x in np.linspace(t[1], t[2], 14, endpoint=False):
            L = lambda P, Q, i, j: P*(t[j]-x)/(t[j]-t[i]) + Q*(x-t[i])/(t[j]-t[i])
            A, B, C = L(a, b, 0, 1), L(b, c, 1, 2), L(c, d, 2, 3)
            out.append(L(L(A, B, 0, 2), L(B, C, 1, 3), 1, 2))
    return out + [p[1] if closed else p[-2]]

def nib(scale):
    """Rounded rectangle held at the pen angle."""
    a = np.linspace(0, 2*math.pi, 28, endpoint=False)
    f = lambda v: np.sign(v)*np.abs(v)**.62
    x, y = f(np.cos(a))*NIB_W/2*scale, f(np.sin(a))*NIB_H/2*scale
    r = math.radians(NIB_ANGLE)
    return np.stack([x*math.cos(r)-y*math.sin(r), x*math.sin(r)+y*math.cos(r)], 1)

WIDTH = {"I": 1, "M": 1.2, "W": 1.17, "J": 1.15, "Æ": 1.15, "Œ": 1.15, "Ж": 1.32, "Ш": 1.32, "Щ": 1.32, "Ю": 1.25, "Ф": 1.25, "Ы": 1.32, "Љ": 1.3, "Њ": 1.3, "I.serif": 1.05}
PEN = {"at": .72*(FINE if BOLD else 1), "ampersand": .9*(FINE if BOLD else 1)}   # lighter pen for signs with small openings
def ink(spec, warp=None, wide=1, pen=1):
    parts = []
    for stroke in spec.split("|"):
        kind, *pts = stroke.split()
        pts = [tuple(map(float, q.split(","))) for q in pts]
        pts = [(x*wide, y) for x, y in pts]
        if warp: pts = [warp(*q) for q in pts]
        if kind == "d":
            path, width = [np.array(pts[0]), np.array(pts[0])+(1.2, .8)], [1.22, 1.22]
        elif kind in "lt":
            a, b = map(np.array, pts); n = np.array([a[1]-b[1], b[0]-a[0]])
            # a light bow keeps straight strokes from looking ruled
            path = [a+(b-a)*t + n*.014*math.sin(math.pi*t) for t in np.linspace(0, 1, 12)]
            width = np.linspace(1.25, .72, 12) if kind == "t" else 1.03-.15*np.linspace(0, 1, 12)
        else:
            path = spline(pts, kind == "o"); t = np.linspace(0, 1, len(path))
            width = np.full(len(path), .97) if kind == "o" else 1.02-.13*t
        xy = [np.array([q[0]*CAP + q[1]*CAP*SLANT, q[1]*CAP + BASE]) for q in path]
        nibs = [q + nib(w*pen) for q, w in zip(xy, width)]
        parts += [MultiPoint(np.vstack(two)).convex_hull for two in zip(nibs, nibs[1:])]
    return unary_union(parts).buffer(2).buffer(-2).simplify(.7)

def wobble(seed):
    """Second version of a letter: the same hand, not the same stroke."""
    r = random.Random(seed); a = [r.uniform(-1, 1) for _ in range(6)]
    return lambda x, y: (x*(1+.05*a[0]) + 2.2*a[1]*math.sin(y/38+3*a[2]), y + 2.0*a[3]*math.sin(x/19+3*a[4]) + .03*a[5]*(x-25))

def polys(shape): return list(shape.geoms) if hasattr(shape, "geoms") else [shape]

shapes, cmap = {}, {32: "space", 160: "space"}
for g, spec in G.items():
    wide = 1.12 if g in DIGITS else 1 if g in PUNCT else WIDTH.get(g, 1.35)
    shapes[g] = ink(spec, None, wide, PEN.get(g, 1))
    if len(g) == 1:
        shapes[g+".alt"] = ink(ALT.get(g, spec), None if g in ALT else wobble("v2"+g), wide); cmap[ord(g)] = g; cmap[ord(g.lower())] = g+".alt"
for c, spec in EXTRA.items():
    g = "uni%04X" % ord(c); wide = WIDTH.get(c, 1.42)
    for suffix, code, path, warp in (("", ord(c), spec, None), (".alt", ord(c.lower()), ALT.get(c, spec), None if c in ALT else wobble("v2"+g))):
        shapes[g+suffix] = ink(path, warp, wide); cmap[code] = g+suffix
for c, latin in SAME.items(): cmap[ord(c)] = latin; cmap[ord(c.lower())] = latin+".alt"
cmap[0x110], cmap[0x111], cmap[0x131] = "uni00D0", "uni00D0.alt", "I.alt"
for g, c in PUNCT.items(): cmap[ord(c)] = g
for i, g in enumerate(DIGITS): cmap[48+i] = g

import unicodedata
bases, MARK_GAP = {}, 26
for mark, chars in ACCENTED.items():
    # a full pen fills the marks or joins them to the letter; the angled ones need the lightest
    light = mark in ("caron", "circumflex", "breve", "ring")
    pen = 1 if mark in ("cedilla", "ogonek", "comma") else (.53 if light else .66) if BOLD else (.64 if light else .82)
    if pen < 1: pen *= FINE
    for c in chars:
        base = unicodedata.normalize("NFD", c)[0]
        base = SAME.get(base, base) if base not in EXTRA else "uni%04X" % ord(base)
        for suffix, code in (("", ord(c)), (".alt", {"Ÿ": 0xFF, "İ": None}.get(c, ord(c.lower()[0])))):
            b, m = shapes[base+suffix], ink(MARKS[mark], pen=pen)
            low = mark in ("cedilla", "ogonek", "comma")
            # center over the slanted axis of the letter, close to its top
            bx = b.bounds; mx = m.bounds; cx = (bx[0]+bx[2])/2 + (SLANT*430 if not low else -SLANT*350)
            if mark == "ogonek": cx = b.intersection(box(-999, -999, 3999, BASE+40)).bounds[2]-45
            m = affinity.translate(m, cx-(mx[0]+mx[2])/2, 0)
            # move a mark that is too close away from the letter, along the slant
            while mark not in ("cedilla", "ogonek") and m.distance(b) < MARK_GAP:
                step = -4 if low else 4; m = affinity.translate(m, step*SLANT, step)
            name = "uni%04X" % ord(c) + suffix
            shapes[name] = unary_union([b, m]); bases[name] = base+suffix
            if code: cmap[code] = name
for suffix, code in (("", 0x141), (".alt", 0x142)):
    name = "uni0141"+suffix; shapes[name] = unary_union([shapes["L"+suffix], ink("l -9,36 30,60")]); cmap[code] = name
for name, code, src in (("exclamdown", 0xA1, "exclam"), ("questiondown", 0xBF, "question")):
    shapes[name] = affinity.translate(affinity.rotate(shapes[src], 180), 0, -120); cmap[code] = name; SYMBOLS.add(name)

# Side bearings: slant-corrected profile of each glyph in bands, spaced to an even gap
bands = np.arange(20, 700, 40)
def profile(shape):
    s = affinity.affine_transform(shape, [1, -SLANT, 0, 1, 0, 0]); lo, hi = [], []
    for y in bands:
        cut = s.intersection(Polygon([(-999, y), (3999, y), (3999, y+40), (-999, y+40)]))
        lo.append(np.nan if cut.is_empty else cut.bounds[0]); hi.append(np.nan if cut.is_empty else cut.bounds[2])
    if np.isnan(lo).all(): lo, hi = [s.bounds[0]]*len(bands), [s.bounds[2]]*len(bands)
    return np.array(lo), np.array(hi)
DEPTH = 95
adv, prof, drawn = {}, {}, dict(shapes)
for g in list(shapes):
    lo, hi = profile(drawn[bases.get(g, g)]); l0, h0 = np.nanmin(lo), np.nanmax(hi)
    left = np.nanmean(np.minimum(np.nan_to_num(lo-l0, nan=DEPTH), DEPTH)); right = np.nanmean(np.minimum(np.nan_to_num(h0-hi, nan=DEPTH), DEPTH))
    ls, rs = SIDE-.45*left+8, SIDE-.45*right+8
    if g in SYMBOLS: ls, rs = max(ls, 60), max(rs, 60)
    if g in bases:
        # a mark wider than its letter must not reach the mark next to it
        m0, _, m1, _ = affinity.affine_transform(shapes[g], [1, -SLANT, 0, 1, 0, 0]).bounds
        ls, rs = max(ls, l0-m0+14), max(rs, m1-h0+14)
    dx = ls-l0; shapes[g] = affinity.translate(shapes[g], dx, 0); adv[g] = round(h0-l0+ls+rs)
    prof[g] = (lo+dx, hi+dx)

letters = [g for g in shapes if g not in SYMBOLS]
root = lambda g: bases.get(g, g)
def kern(a, b):
    """Even out the white between two glyphs; never closer than a minimum gap."""
    gap = adv[a]-prof[a][1] + prof[b][0]
    fill = np.nan_to_num(gap, nan=220); k = WHITE-np.mean(np.minimum(fill, 220))
    return int(round(max(min(k, 45), (MIN_GAP-np.nanmin(gap)) if not np.isnan(gap).all() else -60, -110)))
# Accented letters share the kerning class of their base letter
members = {}
for g in letters: members.setdefault(root(g), []).append(g)
pairs, classk, marks = [], {}, ["period", "comma", "exclam", "question", "exclamdbl", "uni2049", "ellipsis", "quoteright", "quotesingle", "hyphen"]
for a in list(members)+["quoteright", "quotesingle", "hyphen"]:
    for b in list(members)+marks:
        k = kern(a, b)
        if b in ("exclam", "question", "exclamdbl", "uni2049"): k = max(k, 0)
        name = lambda g: "[%s]" % " ".join(members.get(g, [g]))
        classk[a, b] = k if abs(k) > 5 else 0
        if abs(k) > 5: pairs.append(f"  pos {name(a)} {name(b)} {k};")
# Marks can still come close where the base letters do not: single pairs, placed before the classes
close = []
for a in letters:
    others = np.array([shapes[b] for b in letters])
    at = np.array([adv[a]+classk[root(a), root(b)] for b in letters], float)
    space = lambda extra: distance(shapes[a], [affinity.translate(o, x, 0) for o, x in zip(others[near], at[near]+extra)])
    near = np.array([shapes[a].bounds[2]+16 > x+o.bounds[0] for o, x in zip(others, at)])
    if not near.any(): continue
    extra = np.zeros(near.sum())
    while (tight := space(extra) < 16).any(): extra[tight] += 5
    close += [f"  pos {a} {letters[i]} {round(at[i]-adv[a]+e)};" for i, e in zip(np.flatnonzero(near), extra) if e]
pairs = close + pairs

L = [chr(c) for c in range(65, 91)]+[g for g in shapes if g[:3] == "uni" and g+".alt" in shapes]
allg = [g for g in shapes if g not in SYMBOLS]
fea = f"""languagesystem DFLT dflt; languagesystem latn dflt;
@L = [{' '.join(allg)}]; @D = [{' '.join(L)}]; @E = [{' '.join(x+'.alt' for x in L)}];
feature calt {{
 lookup pronoun {{ ignore sub @L [I I.alt]'; ignore sub [I I.alt]' @L; ignore sub @L [quoteright quotesingle hyphen] [I I.alt]'; sub [I I.alt]' by I.serif; }} pronoun;
 lookup vary {{
""" + "\n".join(f"  ignore sub {x}.alt {x}';" for x in L) + "\n" + "\n".join(f"  sub {x} {mid} {x}' by {x}.alt;" for x in L for mid in ("", "@L", "@L @L", "@L space")) + "\n" + \
"\n".join(f"  sub {x}.alt {x}.alt' by {x};" for x in L) + f"""
 }} vary;
}} calt;
feature kern {{
{chr(10).join(pairs)}
}} kern;"""

def glyph(shape):
    pen = TTGlyphPen(None)
    for poly in polys(shape):
        for ring, ccw in [(poly.exterior, False)]+[(r, True) for r in poly.interiors]:
            pts = [(round(x), round(y)) for x, y in ring.coords[:-1]]
            if ring.is_ccw != ccw: pts.reverse()
            pen.moveTo(pts[0]); [pen.lineTo(q) for q in pts[1:]]; pen.closePath()
    return pen.glyph()
order = [".notdef", "space"]+list(shapes)
glyphs = {".notdef": TTGlyphPen(None).glyph(), "space": TTGlyphPen(None).glyph(), **{g: glyph(s) for g, s in shapes.items()}}
fb = FontBuilder(1000, isTTF=True); fb.setupGlyphOrder(order); fb.setupCharacterMap(cmap); fb.setupGlyf(glyphs)
adv.update({".notdef": 400, "space": SPACE})
fb.setupHorizontalMetrics({g: (adv[g], getattr(glyphs[g], "xMin", 0) or 0) for g in order})
fb.setupHorizontalHeader(ascent=ASCENT, descent=DESCENT, caretSlopeRise=1000, caretSlopeRun=round(1000*SLANT))
STYLE_NAME = "Bold Italic" if BOLD and ITALIC else STYLE
fb.setupNameTable({"familyName": NAME, "styleName": STYLE_NAME, "uniqueFontIdentifier": f"0.5;{PS_NAME}",
    "fullName": f"{NAME} {STYLE_NAME}", "psName": PS_NAME, "version": "Version 0.500",
    "copyright": "Copyright 2026 The Walrus Manga Project Authors (https://github.com/alexrayu/walrus-manga)",
    "licenseDescription": "This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org",
    "licenseInfoURL": "https://openfontlicense.org"})
fb.setupOS2(version=4 if COMPACT else 3, sTypoAscender=ASCENT, sTypoDescender=DESCENT, sTypoLineGap=0, usWinAscent=1000, usWinDescent=260, sCapHeight=700, sxHeight=700, fsType=0,
    usWeightClass=700 if BOLD else 400, fsSelection=((0x20*BOLD | 0x01*ITALIC) or 0x40) | 0x80*COMPACT)
fb.font["head"].macStyle, fb.font["head"].fontRevision = BOLD | ITALIC << 1, .5
fb.setupPost(italicAngle=-ANGLE); addOpenTypeFeaturesFromString(fb.font, fea); fb.save(OUT)
print(len(order), "glyphs", len(pairs), "kerning pairs")
