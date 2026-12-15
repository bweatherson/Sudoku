"""Render puzzles.json as a printable PDF book.

usage: python make_pdf.py [letter|a4]
"""
import json, sys
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.colors import black, white, HexColor
from reportlab.pdfgen import canvas

paper = (sys.argv[1] if len(sys.argv) > 1 else "letter").lower()
PAGE = A4 if paper == "a4" else letter
W, H = PAGE
OUT = f"Samurai Sudoku ({'A4' if paper == 'a4' else 'Letter'}).pdf"

data = json.load(open("puzzles.json"))
RC = [tuple(x) for x in data["rc"]]
PUZ = data["puzzles"]
TIERS = []
for p in PUZ:
    if p["tier"] not in [t[0] for t in TIERS]:
        TIERS.append((p["tier"], p["tier_desc"]))
TIER_INDEX = {t: i for i, (t, _) in enumerate(TIERS)}
ORIGINS = [(0, 0), (0, 12), (6, 6), (12, 0), (12, 12)]
INK = HexColor("#1a1a1a")
SOFT = HexColor("#6b6b6b")
FILL = HexColor("#2f5d9e")
SHADE = HexColor("#f0f0f0")


def draw_grid(c, x0, y_top, s, values, given=None, font_scale=0.62, shade=True):
    """Draw the samurai board with top-left corner at (x0, y_top), cell size s."""
    def xy(r, col):
        return x0 + col * s, y_top - (r + 1) * s
    # background
    for (r, col) in RC:
        x, y = xy(r, col)
        c.setFillColor(white)
        c.rect(x, y, s, s, stroke=0, fill=1)
    if shade:  # lightly shade the four shared boxes
        c.setFillColor(SHADE)
        for (r, col) in [(6, 6), (6, 12), (12, 6), (12, 12)]:
            x, y = xy(r + 2, col)
            c.rect(x, y, 3 * s, 3 * s, stroke=0, fill=1)
    # thin lines
    c.setStrokeColor(INK)
    c.setLineWidth(max(0.35, s * 0.018))
    for (r, col) in RC:
        x, y = xy(r, col)
        c.rect(x, y, s, s, stroke=1, fill=0)
    # thick box lines
    c.setLineWidth(max(1.0, s * 0.075))
    c.setLineCap(2)
    for R, C in ORIGINS:
        for k in range(0, 10, 3):
            c.line(x0 + C * s, y_top - (R + k) * s, x0 + (C + 9) * s, y_top - (R + k) * s)
            c.line(x0 + (C + k) * s, y_top - R * s, x0 + (C + k) * s, y_top - (R + 9) * s)
    # digits
    fs = s * font_scale
    for i, (r, col) in enumerate(RC):
        v = values[i]
        if not v:
            continue
        is_given = given is None or given[i]
        c.setFillColor(INK if is_given else FILL)
        c.setFont("Helvetica-Bold" if is_given else "Helvetica", fs)
        x, y = xy(r, col)
        c.drawCentredString(x + s / 2, y + s / 2 - fs * 0.36, str(v))


def dots(c, x, y, n, total=5, r=3.2):
    for k in range(total):
        c.setStrokeColor(INK)
        c.setFillColor(INK if k < n else white)
        c.circle(x + k * (r * 2 + 3), y, r, stroke=1, fill=1)


def footer(c, page):
    c.setFont("Helvetica", 9)
    c.setFillColor(SOFT)
    c.drawCentredString(W / 2, 28, str(page))


def intro_page(c):
    m = 60
    y = H - 110
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 34)
    c.drawCentredString(W / 2, y, "Samurai Sudoku")
    y -= 30
    c.setFont("Helvetica", 14)
    c.setFillColor(SOFT)
    c.drawCentredString(W / 2, y, f"{len(PUZ)} puzzles, from gentle to expert")
    y -= 60
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(m, y, "How to play")
    y -= 22
    c.setFont("Helvetica", 11.5)
    lines = [
        "Five ordinary 9 × 9 sudoku grids overlap: the middle grid shares one",
        "3 × 3 box (shaded) with each of the four corner grids.",
        "",
        "Fill in the empty squares so that, in each of the five grids, every row,",
        "every column and every 3 × 3 box contains the digits 1 to 9 exactly once.",
        "Digits in a shaded box count for both grids it belongs to.",
        "",
        "Every puzzle has exactly one solution, and every puzzle can be solved by",
        "logic alone — no guessing is ever needed. This has been checked by",
        "computer for each puzzle. Solutions are at the back of the book.",
    ]
    for ln in lines:
        c.drawString(m, y, ln)
        y -= 17
    y -= 30
    c.setFont("Helvetica-Bold", 14)
    c.drawString(m, y, "Contents")
    y -= 26
    for t, desc in TIERS:
        ps = [p for p in PUZ if p["tier"] == t]
        dots(c, m + 4, y + 4, TIER_INDEX[t] + 1, len(TIERS))
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(m + 60, y, t)
        c.setFont("Helvetica", 12)
        c.drawRightString(W - m, y, f"puzzles {ps[0]['number']}–{ps[-1]['number']}")
        c.setFont("Helvetica", 10)
        c.setFillColor(SOFT)
        c.drawString(m + 60, y - 14, desc)
        y -= 40
    c.setFont("Helvetica", 10)
    c.setFillColor(SOFT)
    c.drawString(m, y - 6, "Within each section the puzzles get a little harder as you go.")
    c.drawString(m, y - 20, f"Solutions start on page {len(PUZ) + 2}.")


def puzzle_page(c, p, page):
    margin = 36
    s = (W - 2 * margin) / 21
    top_band = 70
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(margin, H - 50, f"Puzzle {p['number']}")
    c.setFont("Helvetica", 13)
    c.drawRightString(W - margin, H - 50, p["tier"])
    tw = c.stringWidth(p["tier"], "Helvetica", 13)
    n = len(TIERS)
    dots(c, W - margin - tw - 12 - (n * 9.4), H - 45.5, TIER_INDEX[p["tier"]] + 1, n)
    grid_h = 21 * s
    y_top = H - top_band - ((H - top_band - 50) - grid_h) / 2
    draw_grid(c, margin, y_top, s, p["puzzle"])
    footer(c, page)


def solutions_pages(c, first_page):
    page = first_page
    margin = 36
    gap = 22
    per = 4
    for k in range(0, len(PUZ), per):
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(margin, H - 46, "Solutions")
        s = min((W - 2 * margin - gap) / 2 / 21, (H - 110 - gap - 2 * 18) / 2 / 21)
        bw = 21 * s
        xs = [W / 2 - gap / 2 - bw, W / 2 + gap / 2]
        ys = [H - 80, H - 80 - bw - gap - 18]
        for j, p in enumerate(PUZ[k:k + per]):
            x, yt = xs[j % 2], ys[j // 2]
            c.setFillColor(INK)
            c.setFont("Helvetica-Bold", 11)
            c.drawString(x, yt, f"Puzzle {p['number']}")
            c.setFont("Helvetica", 10)
            c.setFillColor(SOFT)
            c.drawRightString(x + bw, yt, p["tier"])
            draw_grid(c, x, yt - 6, s, p["solution"], given=[bool(v) for v in p["puzzle"]],
                      font_scale=0.66, shade=True)
        footer(c, page)
        c.showPage()
        page += 1


c = canvas.Canvas(OUT, pagesize=PAGE)
c.setTitle("Samurai Sudoku")
intro_page(c)
footer(c, 1)
c.showPage()
for k, p in enumerate(PUZ):
    puzzle_page(c, p, k + 2)
    c.showPage()
solutions_pages(c, len(PUZ) + 2)
c.save()
print("wrote", OUT)
