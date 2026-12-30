"""Builds Walrus Manga from pen paths: build.py <Regular|Italic|Bold|BoldItalic> <out.ttf> [Compact|Fude|Comic]"""
import sys, math, random
import numpy as np
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box
from shapely.ops import unary_union
from shapely import affinity, distance
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

STYLE, OUT, COMPACT, FUDE = sys.argv[1], sys.argv[2], sys.argv[3:] == ["Compact"], sys.argv[3:] == ["Fude"]
COMIC = sys.argv[3:] == ["Comic"]
NAME = "Walrus Comic" if COMIC else " ".join(["Walrus Manga"]+sys.argv[3:])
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
if FUDE:
    FINE = NIB_W
    NIB_W, NIB_H, NIB_ANGLE = (166, 112, 40) if BOLD else (130, 82, 40)
    FINE /= NIB_W
    SIDE, WHITE, MIN_GAP, SPACE = 54, 126, 78, 300
if COMIC:
    FINE = NIB_W
    NIB_W, NIB_H, NIB_ANGLE = (172, 110, 38) if BOLD else (124, 77, 38)
    FINE /= NIB_W
    SIDE, WHITE, MIN_GAP, SPACE = 54, 128, 62, 330
    ASCENT, DESCENT = 900, -225
CORNER = 31                   # Fude: how far a soft corner reaches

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
# Fude: wide square letters built like kana. b: brush stroke that presses at both ends and in the corners,
# w: sweep that runs out thin; "~" softens a corner. Horizontals rise a little to the right
if FUDE:
    G.update({
    "A": "w 37,101 0,-1|b 36,100 76,-1|b 15,31 61,35",
    "B": "b 4,101 4,0|b 0,96 62,100~ 60,54~ 4,50|b 4,51 70,55~ 69,1~ 0,1",
    "C": "b 66,81 67,100~ 2,96~ 2,2~ 70,6",
    "D": "b 5,101 5,0|b -1,96 72,100~ 71,2~ 0,1",
    "E": "b 4,100 4,1|b 3,96 62,101|b 5,49 54,53|b 3,0 66,4",
    "F": "b 4,100 4,-1|b 3,96 63,101|b 5,47 54,51",
    "G": "b 67,82 67,100~ 2,96~ 2,2~ 70,4~ 70,46|b 40,44 80,48",
    "H": "b 4,101 3,-1|b 70,102 70,-2|b 4,48 70,52",
    "I": "b 4,101 4,-1", "I.serif": "b 3,96 51,100|b 27,99 27,1|b 0,-1 54,3",
    "J": "b 18,96 68,101|w 50,100 50,1~ 18,1 0,24",
    "K": "b 4,101 4,-1|w 67,102 7,40|b 24,54 74,-1",
    "L": "b 4,101 4,1 66,4",
    "M": "b 3,-1 4,101|b 4,100 44,30|w 84,101 44,30|b 85,102 86,-1",
    "N": "b 4,-1 4,101|b 4,99 67,2|b 69,102 69,0",
    "O": "b 42,99 3,95~ 2,2~ 44,1|b 24,97 74,101~ 73,2~ 26,1",
    "P": "b 4,101 4,-1|b 0,96 68,100~ 67,43~ 5,39",
    "Q": "b 42,99 3,95~ 2,2~ 44,1|b 24,97 74,101~ 73,2~ 26,1|b 44,28 82,-12",
    "R": "b 4,101 4,-1|b 0,96 67,100~ 66,46~ 5,42|b 32,43 76,-1",
    "S": "b 64,82 64,100~ 3,96~ 3,52~ 68,53~ 68,2~ 0,1",
    "T": "b -2,95 74,101|b 37,98 37,-1",
    "U": "b 4,101 3,1~ 69,1~ 70,102",
    "V": "b 0,101 36,0|w 74,103 36,0",
    "W": "b 0,101 21,1|w 47,82 21,1|b 47,82 71,1|w 96,103 71,1",
    "X": "w 71,102 0,-1|b 2,101 74,-1",
    "Y": "b 0,101 36,50|w 74,103 36,50|b 36,52 36,-1",
    "Z": "b 2,96 67,101|w 67,100 2,2|b 2,0 73,4",
    "zero": "b 36,99 3,95~ 2,2~ 38,1|b 18,97 60,101~ 59,2~ 20,1",
    "one": "w 27,101 0,76|b 28,101 28,-1", "two": "b 2,80 3,97~ 59,101~ 58,58 2,2|b 2,0 66,4",
    "three": "b 2,96 59,101~ 57,54~ 20,51|b 20,52 63,55~ 62,1~ 0,3", "four": "w 44,101 0,30|b 0,29 70,33|b 46,68 46,-1",
    "five": "b 10,97 60,101|b 10,97 8,54|b 8,54 62,58~ 61,1~ 0,3", "six": "b 56,100 3,95~ 2,2~ 61,3~ 61,56~ 5,52",
    "seven": "b 0,95 62,101|w 62,100 20,-1", "eight": "b 30,97 5,95~ 5,53~ 56,54~ 56,100~ 26,97|b 26,53 1,52~ 1,1~ 62,2~ 62,56~ 28,53",
    "nine": "b 57,48 3,46~ 4,96~ 60,100~ 59,2~ 10,0",
    "question": "b 2,82 3,97~ 54,101~ 53,58~ 27,52 27,33|d 26,3", "uni2049": "t 12,102 5,33|d 3,3|b 46,82 47,97~ 96,101~ 95,58~ 70,52 70,33|d 69,3",
    "dollar": "b 60,78 60,91~ 3,87~ 3,52~ 63,52~ 63,11~ 0,9|b 34,110 31,-10",
    })
    ALT = {
    "A": "w 40,102 1,0|b 38,101 74,0|b 13,26 63,31", "E": "b 5,102 4,0|b 3,98 58,101|b 5,45 58,50|b 3,1 69,3", "H": "b 5,102 4,0|b 68,100 69,-1|b 4,43 69,48",
    "N": "b 5,0 4,102|b 4,98 68,0|b 67,101 69,1", "O": "b 42,101 4,97~ 2,2~ 72,3~ 74,99~ 24,96", "R": "b 5,102 4,0|b 0,94 64,101~ 65,49~ 5,44|b 28,45 73,-1",
    "S": "b 61,85 61,101~ 4,97~ 4,56~ 69,55~ 69,3~ 1,0", "T": "b 0,97 72,100|b 35,99 38,0", "L": "b 5,102 4,2 62,3", "G": "b 65,84 66,101~ 3,97~ 2,2~ 71,3~ 71,50|b 44,47 79,50",
    "I": "b 5,102 3,0", "M": "b 2,0 4,102|b 4,100 45,35|w 85,102 45,35|b 85,101 87,0"}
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
if FUDE:
    EXTRA.update({
    "Æ": "w 45,101 0,-1|b 45,100 45,1|b 18,32 45,35|b 43,97 96,101|b 45,50 86,54|b 44,0 100,4",
    "Œ": "b 50,99 3,96~ 2,2~ 50,1|b 50,100 50,1|b 48,97 98,101|b 50,50 88,54|b 48,0 102,4",
    "Ø": G["O"]+"|w 86,108 -8,-8", "ẞ": "b 4,-1 4,97~ 62,101|b 62,100 34,58|b 34,57 68,56~ 67,1~ 24,2", "Ð": G["D"]+"|b -14,48 34,52", "Þ": "b 4,101 4,-1|b 4,76 68,80~ 67,26~ 5,23",
    "Б": "b 4,100 4,1|b 3,96 62,101|b 4,53 69,56~ 68,1~ 0,1", "Г": "b 4,100 4,-1|b 3,96 63,101", "Ґ": "b 4,100 4,-1|b 3,96 62,100 64,120",
    "Д": "b 18,97 66,101|w 20,98 8,4|b 66,100 66,4|b -4,2 80,6|b -2,4 -2,-18|b 79,6 79,-17", "Ж": "b 45,101 45,-1|b 2,100 43,50|w 43,51 0,-1|w 88,102 47,50|b 47,51 90,-1",
    "З": "b 3,96 61,101~ 59,54~ 20,51|b 20,52 67,55~ 66,1~ 0,3", "И": "b 4,101 4,1|w 69,100 4,2|b 71,102 71,-1", "Л": "w 21,98 20,8~ -4,-1|b 19,97 70,101 70,-1", "П": "b 4,99 4,-1|b 2,96 71,101 71,-1",
    "Ф": "b 49,110 49,-8|b 47,84 3,81~ 3,20~ 51,18|b 47,82 96,86~ 95,20~ 49,18", "Ц": "b 4,101 4,3|b 65,101 65,4|b 2,2 80,5 80,-18", "Ч": "b 4,101 4,48~ 67,51|b 68,102 68,-1",
    "Ш": "b 4,101 4,3|b 45,101 45,3|b 86,102 86,3|b 2,2 88,5", "Щ": "b 4,101 4,3|b 43,101 43,3|b 82,102 82,3|b 2,2 97,5 97,-18", "Ъ": "b -5,96 21,99|b 21,100 21,1|b 21,53 82,56~ 81,1~ 17,1",
    "Ы": "b 4,101 4,1|b 4,53 58,56~ 57,1~ 0,1|b 86,102 86,-1", "Ь": "b 4,101 4,1|b 4,53 69,56~ 68,1~ 0,1", "Э": "b 3,82 3,96~ 69,100~ 69,2~ 0,3|b 27,49 69,52", "Ю": "b 4,101 4,-1|b 4,49 34,51|b 70,99 36,95~ 35,2~ 72,1|b 52,97 98,101~ 97,2~ 54,1",
    "Я": "b 67,101 67,-1|b 71,100 4,96~ 4,48~ 67,47|w 38,47 0,-1", "Є": "b 66,81 67,100~ 2,96~ 2,2~ 70,6|b 4,49 48,52",
    "Ђ": "b -3,96 58,101|b 20,98 20,-1|b 20,53 73,56~ 71,4~ 44,-8", "Ћ": "b -3,96 58,101|b 20,98 20,-1|b 20,53 73,56~ 72,-1", "Љ": "w 19,98 18,8~ -4,-1|b 17,97 55,100 55,1|b 55,53 104,56~ 103,1~ 51,1",
    "Њ": "b 4,101 4,-1|b 54,101 54,1|b 4,49 54,52|b 54,53 104,56~ 103,1~ 50,1", "Џ": "b 4,101 4,3|b 68,101 68,4|b 2,2 70,5|b 37,4 37,-18"})
    ALT.update({"И": "b 5,102 4,0|w 70,101 5,3|b 69,100 72,0"})
# Comic: wide, round and open, upright, with a quick pen
def arc(cx, cy, rx, ry, a, b, lean=.05):
    """Points along an ellipse from angle a to b, leaning a little like a hand-drawn round."""
    n = max(2, round(abs(b-a)/32)); t = [math.radians(a+(b-a)*i/n) for i in range(n+1)]
    return [(cx+rx*math.cos(u)+lean*ry*math.sin(u), cy+ry*math.sin(u)) for u in t]
def pts(p): return " ".join(f"{x:.1f},{y:.1f}" for x, y in p)
def ring(cx, cy, rx, ry): return "o "+pts(arc(cx, cy, rx, ry, 100, 460)[:-1])
def bow(*a): return "s "+pts(arc(*a))
if COMIC:
    G.update({
    "A": "l 36,101 0,-1|l 35,100 71,-1|l 13,31 60,35",
    "B": "l 6,101 4,0|s 5,99 28,101 48,92 49,72 34,57 10,53|s 10,53 38,55 59,42 58,17 36,2 5,1",
    "C": bow(38, 50, 38, 51, 46, 308), "D": "l 6,101 4,0|s 5,99 32,98 61,82 71,52 61,20 33,3 5,1",
    "E": "l 6,100 4,1|l 6,99 54,101|l 9,50 46,54|l 4,1 57,4", "F": "l 6,100 4,-1|l 6,99 55,101|l 9,48 46,52",
    "G": bow(40, 50, 40, 51, 48, 318)+"|l 73,44 71,9|l 44,42 82,46",
    "H": "l 6,101 4,-1|l 64,102 61,-1|l 9,48 62,53", "I": "l 6,101 4,-1", "I.serif": "l 24,99 23,1|l 2,97 46,101|l 0,0 45,3",
    "J": "s 44,99 45,52 40,16 22,0 0,15|l 20,97 64,101", "K": "l 6,101 4,-1|l 58,102 7,42|l 21,53 65,-1", "L": "l 6,101 4,2|l 4,2 52,4",
    "M": "l 2,-1 11,101|l 11,100 41,28|l 41,28 74,102|l 74,101 81,-1", "N": "l 4,-1 6,101|l 6,100 60,1|l 60,1 64,102",
    "O": ring(41, 50, 41, 51), "P": "l 6,101 4,-1|s 5,99 34,101 57,88 56,62 36,47 6,44",
    "Q": ring(41, 50, 41, 51)+"|l 48,27 84,-10", "R": "l 6,101 4,-1|s 5,99 32,101 53,88 50,65 32,53 6,50|l 27,51 65,-1",
    "S": "s 56,87 37,101 13,94 6,76 20,60 44,48 57,28 45,6 21,0 0,12", "T": "l -2,96 66,101|l 34,98 31,-1",
    "U": "s 5,101 3,52 9,17 31,0 54,14 62,52 64,102", "V": "l 0,101 31,0|l 31,0 67,103",
    "W": "l 0,101 20,0|l 20,0 45,76|l 45,76 66,0|l 66,0 93,103", "X": "l 2,101 63,-1|l 65,102 0,-1", "Y": "l 0,101 32,49|l 66,103 23,-2", "Z": "l 3,97 59,101|l 59,100 1,1|l 1,1 63,4",
    "zero": ring(31, 50, 31, 51), "one": "l 1,79 25,101|l 25,101 23,-1", "two": "s 3,79 20,100 46,95 51,70 28,30 1,1|l 1,1 58,4",
    "three": "s 3,90 26,101 48,88 42,65 17,54|s 17,54 45,52 55,30 40,4 0,8", "four": "l 41,101 0,31|l 0,31 63,35|l 45,67 42,-1",
    "five": "l 11,99 54,101|l 11,99 7,56|s 7,56 36,62 56,44 48,13 26,0 0,8", "six": "s 48,100 21,80 4,42 13,8 34,0 54,16 51,44 30,56 7,38",
    "seven": "l 1,97 56,101|s 56,101 33,56 18,-1", "eight": "o 29,54 7,74 14,97 33,101 50,90 47,70 29,54 4,32 7,6 31,0 54,12 51,38",
    "nine": "s 50,66 35,46 11,50 4,74 16,97 36,100 52,84 50,48 38,20 14,-1", "question": "s 2,83 20,101 45,95 47,72 26,54 23,33|d 21,3", "uni2049": "t 12,102 5,33|d 3,3|s 44,83 62,101 87,95 89,72 68,54 65,33|d 63,3",
    "dollar": "s 53,80 35,92 12,85 8,69 26,56 48,45 53,26 40,10 18,8 0,19|l 33,109 25,-9",
    })
    ALT = {
    "A": "l 34,102 1,-1|l 33,101 73,0|l 11,27 62,31", "E": "l 5,101 5,0|l 4,98 56,100|l 9,46 48,51|l 5,2 55,5", "G": bow(39, 51, 39, 50, 52, 315)+"|l 71,46 71,10|l 46,45 80,48",
    "H": "l 5,102 5,0|l 62,100 62,0|l 9,44 62,50", "I": "l 5,102 5,0", "L": "l 5,102 5,2|l 5,2 55,3", "N": "l 5,0 5,102|l 5,100 62,3|l 62,1 63,101",
    "O": ring(40, 50, 40, 50), "R": "l 5,102 5,0|s 5,99 30,102 52,90 51,68 33,52 6,47|l 25,49 63,0", "S": "s 54,89 34,101 11,92 8,74 24,59 47,46 57,25 42,4 19,0 1,14",
    "T": "l 0,98 67,100|l 32,99 33,0", "M": "l 3,0 10,102|l 10,100 42,32|l 42,32 73,101|l 73,101 82,0", "C": bow(38, 50, 38, 50, 50, 312),
    }
    EXTRA.update({
    "Æ": "l 43,101 0,-1|l 43,100 43,1|l 17,32 43,35|l 41,98 90,101|l 43,51 80,55|l 43,1 93,4", "Œ": "s 48,99 28,98 9,80 0,50 8,19 27,2 48,2|l 48,100 47,1|l 46,98 94,101|l 47,51 84,55|l 47,1 97,4",
    "Ø": G["O"]+"|l 78,108 2,-8", "ẞ": "l 4,-1 5,70|s 5,70 13,95 34,101 54,93|l 54,93 32,60|s 32,60 56,48 58,18 42,1 21,5", "Ð": G["D"]+"|l -11,49 34,52", "Þ": "l 6,101 4,-1|s 6,79 38,81 57,66 53,38 32,26 6,25",
    "Б": "l 6,99 4,1|l 6,99 53,101|s 9,55 36,56 56,40 53,14 31,2 5,1", "Г": "l 6,100 4,-1|l 6,99 54,101", "Ґ": "l 6,100 4,-1|l 6,99 53,99|l 53,99 56,119",
    "Д": "s 20,99 19,48 6,4|l 20,98 60,101|l 60,101 59,5|l -4,3 74,6|l -3,4 -4,-18|l 73,6 71,-17", "Ж": "l 46,101 44,-1|l 3,100 43,50|l 43,52 0,-1|l 87,102 46,50|l 46,52 90,-1",
    "З": "s 2,88 26,101 49,88 43,65 17,54|s 17,54 46,52 57,30 41,4 0,9", "И": "l 6,101 4,1|l 4,1 61,99|l 63,102 61,-1", "Л": "s 21,99 20,44 13,10 -2,1|l 21,98 61,101|l 61,101 60,-1", "П": "l 6,99 4,-1|l 6,99 63,101|l 63,101 61,-1",
    "Ф": "l 48,109 44,-8|"+ring(46, 51, 46, 34), "Ц": "l 6,101 4,3|l 60,101 59,4|l 4,2 71,5|l 71,5 69,-18", "Ч": "s 4,101 3,68 14,50 58,54|l 62,102 60,-1",
    "Ш": "l 6,101 4,3|l 44,101 43,3|l 84,102 82,3|l 4,2 82,4", "Щ": "l 6,101 4,3|l 43,101 42,3|l 81,102 79,3|l 4,2 92,5|l 92,5 90,-18", "Ъ": "l -5,97 20,100|l 20,100 18,1|s 19,55 52,55 71,37 64,10 42,1 16,1",
    "Ы": "l 6,101 4,1|s 9,55 34,55 52,38 46,11 28,1 5,1|l 78,102 76,-1", "Ь": "l 6,101 4,1|s 9,55 36,55 56,38 51,11 30,1 5,1", "Э": bow(28, 50, 38, 51, 132, -128)+"|l 22,49 64,52",
    "Ю": "l 6,101 4,-1|l 9,49 32,51|"+ring(70, 50, 38, 51), "Я": "l 58,101 56,-1|s 62,99 30,101 8,87 10,63 28,51 57,49|l 35,50 0,-1", "Є": G["C"]+"|l 6,49 46,52",
    "Ђ": "l -3,97 54,101|l 20,98 18,-1|s 19,48 42,58 61,46 60,16 40,-6", "Ћ": "l -3,97 54,101|l 20,98 18,-1|s 19,48 42,58 60,44 60,-1", "Љ": "s 20,99 19,44 12,10 -2,1|l 20,98 54,101|l 54,101 52,1|s 53,55 82,54 98,37 92,10 72,1 50,1",
    "Њ": "l 6,101 4,-1|l 52,101 50,1|l 9,50 51,53|s 51,55 80,54 96,37 90,10 70,1 48,1", "Џ": "l 6,101 4,3|l 60,101 59,4|l 4,2 59,5|l 33,4 31,-18"})
    ALT["И"] = "l 5,102 5,0|l 5,3 62,101|l 61,100 62,0"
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

LIGHT = .87 if BOLD else .84     # width of the stroke between its presses
def brush(pts, sweep, free=(1, 1)):
    """Japanese brush stroke: pressed start, lighter run, swelling corners, then a stop or a run-out."""
    p = [np.array(q[:2], float) for q in pts]; soft = [q[2] for q in pts]; out, corners = [p[0]], []
    for i in range(1, len(p)-1):
        a, q, b = p[i-1], p[i], p[i+1]; la, lb = np.linalg.norm(a-q), np.linalg.norm(b-q)
        if not soft[i]: corners.append(len(out)); out.append(q); continue
        ra, rb = min(CORNER, la*(.5 if soft[i-1] else .9)), min(CORNER, lb*(.5 if soft[i+1] else .9)); u, v = q+(a-q)/la*ra, q+(b-q)/lb*rb
        for j, t in enumerate(np.linspace(0, 1, 11)):
            if j == 5: corners.append(len(out))
            out.append((1-t)**3*u+3*t*(1-t)**2*(u+(q-u)*.68)+3*t*t*(1-t)*(v+(q-v)*.68)+t**3*v)
    out.append(p[-1]); path, marks = [out[0]], []
    for i, (a, b) in enumerate(zip(out, out[1:])):
        n = max(1, int(np.linalg.norm(b-a)/4)); d = np.array([a[1]-b[1], b[0]-a[0]])*(.012 if n > 5 else 0)
        path += [a+(b-a)*t/n + d*math.sin(math.pi*t/n) for t in range(1, n+1)]
        if i+1 in corners: marks.append(len(path)-1)
    s = np.r_[0, np.cumsum([np.linalg.norm(b-a) for a, b in zip(path, path[1:])])]; L = s[-1]
    w = LIGHT+(1.1-LIGHT)*free[0]*np.exp(-(s/14)**2)
    for m in marks: w = np.maximum(w, LIGHT+(1.0-LIGHT)*np.exp(-((s-s[m])/15)**2))
    return path, (1.08-.72*(s/L)**1.35 if sweep else np.maximum(w, LIGHT+(1.0-LIGHT)*free[1]*np.exp(-((L-s)/10)**2)))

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
    # an end that runs into another stroke is not pressed, or the join grows a bump
    raw = [[tuple(map(float, q.strip("~").split(","))) for q in z.split()[1:]] for z in spec.split("|")] if FUDE else []
    def is_free(i, e): return not any(LineString(o).distance(Point(e)) < 7 and min(math.dist(o[0], e), math.dist(o[-1], e)) > 9 for j, o in enumerate(raw) if j != i and len(o) > 1)
    for i, stroke in enumerate(spec.split("|")):
        kind, *pts = stroke.split()
        soft = [q.endswith("~") for q in pts]; pts = [tuple(map(float, q.strip("~").split(","))) for q in pts]
        pts = [(x*wide, y) for x, y in pts]
        if warp: pts = [warp(*q) for q in pts]
        if kind in "bw" or FUDE and kind == "l": path, width = brush([(*q, z) for q, z in zip(pts, soft)], kind == "w", (is_free(i, raw[i][0]), is_free(i, raw[i][-1])))
        elif kind == "d":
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

# Comic: every letter stands a little differently. lean of the stems, rise of the bars, height on the line, size.
# Vowels mostly lean against the consonants, because the two usually stand side by side
DANCE = {"A": (.03, .02, -2, 1.02), "E": (-.035, .035, -1.5, .98), "I": (.06, 0, 1.5, 1.03), "O": (-.03, .02, -2.5, .98), "U": (-.04, .03, 2, .98), "Y": (.02, .01, -3, 1.03),
"T": (.05, .03, 2.5, 1), "N": (.035, .02, 2, 1.01), "S": (.055, .01, 1.5, 1.03), "R": (.02, .035, -1, 1.02), "H": (.045, .03, 1.5, 1), "L": (-.025, .02, -2, 1.03), "D": (.03, .03, 2, .99),
"C": (.045, .02, 2, 1), "M": (-.02, .025, 1, .98), "W": (.03, .02, 2, .99), "F": (.045, .03, -2.5, 1.03), "G": (.02, .025, -2, 1.01), "P": (.035, .02, -2.5, 1.02), "B": (.05, .02, 1.5, 1),
"V": (.03, .01, 1, 1), "K": (.04, .02, -1.5, 1.03), "J": (.045, .02, -2, 1.02), "X": (.02, .02, 1.5, .99), "Q": (-.02, .02, 1.5, .98), "Z": (.03, .03, -1, 1.01)}
SWING = 1.5                   # how much the letters dance: 0 stands still, above 2 they topple
def dance(g, second=False, warp=None):
    if not COMIC or g in PUNCT: return warp
    r = random.Random("dance"+g); lean, rise, up, size = DANCE.get(g, (r.uniform(-.035, .055), r.uniform(.005, .035), r.uniform(-2.5, 2.5), r.uniform(.98, 1.03)))
    if g in DIGITS or g == "I.serif": lean, rise, up, size = lean*.6, rise*.5, up*.4, 1
    if second: lean, rise, up, size = .015-lean*.8, rise*.5, -up, 2-size
    lean, rise, up, size = lean*SWING, rise*SWING, up*SWING, 1+(size-1)*SWING
    def move(x, y):
        if warp: x, y = warp(x, y)
        return x*size+lean*(y-50), y*size+rise*(x-35)+up
    return move

def polys(shape): return list(shape.geoms) if hasattr(shape, "geoms") else [shape]

shapes, cmap = {}, {32: "space", 160: "space"}
for g, spec in G.items():
    wide = (1 if g in PUNCT or g[0] == "I" else 1.07) if FUDE else (1 if g in PUNCT or g[0] == "I" else 1.1 if g in DIGITS or g in "MW" else 1.27 if g in "BCES" else 1.2) if COMIC else 1.12 if g in DIGITS else 1 if g in PUNCT else WIDTH.get(g, 1.35)
    shapes[g] = ink(spec, dance(g), wide, PEN.get(g, 1))
    if len(g) == 1:
        shapes[g+".alt"] = ink(ALT.get(g, spec), dance(g, True, None if g in ALT else wobble("v2"+g)), wide); cmap[ord(g)] = g; cmap[ord(g.lower())] = g+".alt"
for c, spec in EXTRA.items():
    g = "uni%04X" % ord(c); wide = 1.05 if FUDE else 1.17 if COMIC else WIDTH.get(c, 1.42)
    for suffix, code, path, warp in (("", ord(c), spec, None), (".alt", ord(c.lower()), ALT.get(c, spec), None if c in ALT else wobble("v2"+g))):
        shapes[g+suffix] = ink(path, dance(g, suffix == ".alt", warp), wide); cmap[code] = g+suffix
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
if COMIC:
    # Clip Studio Paint ignores kerning. So as much of it as possible moves into the margins of the letters themselves,
    # fitted over the letter pairs of real text; the kerning below only mends what is left.
    from collections import Counter
    from scipy.optimize import lsq_linear
    from text import TEXT, CYRILLIC
    names = {c: cmap[ord(c)] for c in set((TEXT+CYRILLIC).upper()) if c.isalpha()}; count = Counter()
    for t in (TEXT.upper(), CYRILLIC.upper()): count.update((names[x], names[z]) for x, z in zip(t, t[1:]) if x in names and z in names)
    roots = [g for g in members if g in set(names.values()) or g.split(".")[0] in set(names.values())]; at = {g: i for i, g in enumerate(roots)}; n = len(roots); A, y = [], []
    for x in roots:
        for z in roots:
            w = count[x.split(".")[0], z.split(".")[0]]+.02
            if w < .1 and x[:3] != z[:3]: continue
            row = np.zeros(2*n); row[at[x]] = row[n+at[z]] = w**.5; A.append(row); y.append(kern(x, z)*w**.5)
    for i in range(2*n): row = np.zeros(2*n); row[i] = .4; A.append(row); y.append(-4)
    fit = lsq_linear(np.array(A), np.array(y), (-46, 25)).x
    for _ in range(8):      # no pair of real text may come nearer than CLEAR, even without kerning
        CLEAR = 46; more, want = [], []
        for x in roots:
            for z in roots:
                w = count[x.split(".")[0], z.split(".")[0]]; gap = adv[x]-prof[x][1]+prof[z][0]
                step = [np.nanmin(adv[x]-prof[x][1]+np.roll(prof[z][0], k)) for k in (-1, 0, 1) if not np.isnan(prof[x][1]+np.roll(prof[z][0], k)).all()]
                if not w or not step: continue
                short = CLEAR-(min(step)+fit[at[x]]+fit[n+at[z]])
                if short > 0: row = np.zeros(2*n); row[at[x]] = row[n+at[z]] = 4; more.append(row); want.append(4*(CLEAR+4-min(step)))
        if not more: break
        A += more; y += want; fit = lsq_linear(np.array(A), np.array(y), (-46, 25)).x
    for g in letters:
        if root(g) not in at: continue
        r_, l = round(fit[at[root(g)]]), round(fit[n+at[root(g)]])
        shapes[g] = affinity.translate(shapes[g], l, 0); adv[g] += l+r_; prof[g] = (prof[g][0]+l, prof[g][1]+l)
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
VERSION = "0.6" if COMIC else "0.5"
STYLE_NAME = "Bold Italic" if BOLD and ITALIC else STYLE
fb.setupNameTable({"familyName": NAME, "styleName": STYLE_NAME, "uniqueFontIdentifier": f"{VERSION};{PS_NAME}",
    "fullName": f"{NAME} {STYLE_NAME}", "psName": PS_NAME, "version": f"Version {VERSION}00",
    "copyright": "Copyright 2026 The Walrus Manga Project Authors (https://github.com/alexrayu/walrus-manga)",
    "licenseDescription": "This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org",
    "licenseInfoURL": "https://openfontlicense.org"})
fb.setupOS2(version=4 if COMPACT else 3, sTypoAscender=ASCENT, sTypoDescender=DESCENT, sTypoLineGap=0, usWinAscent=1000, usWinDescent=260, sCapHeight=700, sxHeight=700, fsType=0,
    usWeightClass=700 if BOLD else 400, fsSelection=((0x20*BOLD | 0x01*ITALIC) or 0x40) | 0x80*COMPACT)
fb.font["head"].macStyle, fb.font["head"].fontRevision = BOLD | ITALIC << 1, float(VERSION)
fb.setupPost(italicAngle=-ANGLE); addOpenTypeFeaturesFromString(fb.font, fea); fb.save(OUT)
print(len(order), "glyphs", len(pairs), "kerning pairs")
