#!/usr/bin/env python3
"""
Render 600x800 grayscale PNG learning flashcards for Kindle 10th gen KOReader sleep screen.
30 grammar cards (from data/grammar_cards.json) + 30 high-value B1-B2 vocabulary/verb cards
(from data/lexicon/lexicon.jsonl).
"""
import json
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path("/home/antigravity/kindle-deutsch")
CARDS_JSON = ROOT / "data/grammar_cards.json"
LEX_PATH = ROOT / "data/lexicon/lexicon.jsonl"
OUT_DIR = ROOT / "dist/kindle/koreader/screensaver-deutsch"

W, H = 600, 800

FONT_REG_CANDS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
]
FONT_BOLD_CANDS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
]


def pick_font(cands, size):
    for p in cands:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def render_grammar_card(card, f_title, f_head, f_cell, f_note, f_small, out_path):
    img = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(img)

    # Outer border
    d.rectangle([20, 20, W - 20, H - 20], outline=0, width=3)
    # Header bar
    d.rectangle([20, 20, W - 20, 125], fill=25)
    d.text((40, 34), f"DEUTSCH LERNEN  ·  {card['level']}  ·  GRAMMATIK", fill=230, font=f_small)
    title_lines = textwrap.wrap(card["title"], width=30)[:2]
    y = 60
    for tl in title_lines:
        d.text((40, y), tl, fill=255, font=f_title)
        y += 30

    # Table
    rows = card["rows"]
    ncols = max(len(r) for r in rows)
    tx0, tx1 = 36, W - 36
    col_w = (tx1 - tx0) // ncols
    ty = 150

    for ridx, row in enumerate(rows):
        # Compute row height based on wrapped lines
        wrapped = [textwrap.wrap(str(c), width=max(10, col_w // 10)) or [""] for c in row]
        max_lines = max(len(w) for w in wrapped)
        rh = max(42, max_lines * 24 + 16)
        if ridx == 0:
            d.rectangle([tx0, ty, tx1, ty + rh], fill=225, outline=0, width=2)
        else:
            d.rectangle([tx0, ty, tx1, ty + rh], fill=255 if ridx % 2 == 1 else 245, outline=0, width=1)
        for cidx, lines in enumerate(wrapped):
            cx = tx0 + cidx * col_w
            if cidx > 0:
                d.line([(cx, ty), (cx, ty + rh)], fill=0, width=1)
            ly = ty + 8
            font = f_head if ridx == 0 or cidx == 0 else f_cell
            for ln in lines:
                d.text((cx + 8, ly), ln, fill=0, font=font)
                ly += 24
        ty += rh

    # Note box at bottom
    ny = max(ty + 28, H - 210)
    d.rectangle([36, ny, W - 36, H - 65], fill=242, outline=0, width=2)
    d.text((50, ny + 12), "MẸO NHỚ (TIẾNG VIỆT):", fill=0, font=f_head)
    note_lines = textwrap.wrap(card["note_vi"], width=44)[:5]
    ly = ny + 42
    for nl in note_lines:
        d.text((50, ly), nl, fill=0, font=f_note)
        ly += 26

    d.text((40, H - 48), "Kindle-Deutsch · KOReader Sleep Screen Flashcard", fill=90, font=f_small)
    img.save(out_path, optimize=True)


def render_vocab_card(idx, entries, f_title, f_head, f_cell, f_small, out_path):
    img = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(img)
    d.rectangle([20, 20, W - 20, H - 20], outline=0, width=3)
    d.rectangle([20, 20, W - 20, 110], fill=25)
    d.text((40, 32), f"DEUTSCH LERNEN  ·  WORTSCHATZ B1–B2  ·  #{idx:02d}", fill=230, font=f_small)
    d.text((40, 62), "Từ vựng trọng tâm A2 → B2", fill=255, font=f_title)

    y = 135
    art_map = {"m": "der ■ ", "f": "die ● ", "n": "das ▲ ", "pl": "die (Pl.) "}
    for e in entries:
        if e["pos"] == "noun":
            head = f"{art_map.get(e['gender'], '')}{e['lemma']}"
            if e.get("plural"):
                head += f", Pl. {e['plural']}"
        elif e["pos"] == "verb":
            v = e.get("verb") or {}
            vp = [p for p in (v.get("praet"), v.get("partizip2")) if p]
            head = f"{e['lemma']} ({', '.join(vp)})" if vp else e["lemma"]
        else:
            head = f"{e['lemma']} [{e['pos']}]"

        vi = "; ".join((e.get("vi") or [])[:2])
        en = "; ".join((e.get("en") or [])[:2])
        d.text((40, y), head[:46], fill=0, font=f_head)
        y += 28
        d.text((52, y), f"VI: {vi[:48]}", fill=20, font=f_cell)
        y += 25
        if en:
            d.text((52, y), f"EN: {en[:50]}", fill=80, font=f_small)
            y += 22
        d.line([(40, y + 6), (W - 40, y + 6)], fill=180, width=1)
        y += 18

    d.text((40, H - 48), "Kindle-Deutsch · KOReader Sleep Screen Flashcard", fill=90, font=f_small)
    img.save(out_path, optimize=True)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    f_title = pick_font(FONT_BOLD_CANDS, 24)
    f_head = pick_font(FONT_BOLD_CANDS, 18)
    f_cell = pick_font(FONT_REG_CANDS, 17)
    f_note = pick_font(FONT_REG_CANDS, 18)
    f_small = pick_font(FONT_REG_CANDS, 14)

    cards = json.loads(CARDS_JSON.read_text(encoding="utf-8"))
    for c in cards:
        render_grammar_card(c, f_title, f_head, f_cell, f_note, f_small, OUT_DIR / f"grammatik_{c['id']}.png")

    # Select 150 high-value B1-B2 nouns & verbs with Vietnamese glosses -> 30 cards (5 words/card)
    selected = []
    with open(LEX_PATH, "r", encoding="utf-8") as f:
        for line in f:
            e = json.loads(line)
            r = e.get("rank")
            if r and 1500 <= r <= 5500 and e["pos"] in ("noun", "verb", "adj") and e.get("vi") and e.get("en"):
                if e["pos"] == "noun" and not e.get("gender"):
                    continue
                selected.append(e)
                if len(selected) >= 150:
                    break

    for i in range(30):
        batch = selected[i * 5:(i + 1) * 5]
        if batch:
            render_vocab_card(i + 1, batch, f_title, f_head, f_cell, f_small, OUT_DIR / f"wortschatz_{i+1:02d}.png")

    pngs = list(OUT_DIR.glob("*.png"))
    total_kb = sum(p.stat().st_size for p in pngs) // 1024
    print(f"Generated {len(pngs)} screensaver PNGs ({total_kb} KB total) in {OUT_DIR}")


if __name__ == "__main__":
    main()
