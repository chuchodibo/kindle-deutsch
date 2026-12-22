#!/usr/bin/env python3
"""
NLP-powered German Classics EPUB3 Annotator for Vietnamese learners (A2 -> B2).
Uses spaCy de_core_news_md + data/lexicon/lexicon.jsonl to attach:
- Vocabulary popup footnotes (gender markers, plural, verb forms, VI + EN)
- Grammar popup footnotes in Vietnamese (Präteritum, Konjunktiv I/II, separable verbs, Passiv, Nebensatz)
- Pre-reading Wortschatz list, post-chapter Wortschatz table & Grammatik summary box.
"""
import html
import json
import re
import subprocess
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import spacy

ROOT = Path("/home/antigravity/kindle-deutsch")
TEXTS_DIR = ROOT / "build/books/texts"
LEX_PATH = ROOT / "data/lexicon/lexicon.jsonl"
OUT_DIR = ROOT / "dist/kindle/documents/Deutsch/1_Bücher"
EPUBCHECK = ROOT / "data/cache/epubcheck-5.1.0/epubcheck.jar"

CSS = """
body { font-family: Georgia, serif; line-height: 1.55; margin: 0.75em; }
h1 { font-size: 1.35em; border-bottom: 2px solid #000; padding-bottom: 0.25em; }
h2 { font-size: 1.12em; margin-top: 1.1em; }
.meta { font-size: 0.88em; font-style: italic; }
.box { border: 1px solid #000; padding: 0.55em 0.7em; margin: 0.8em 0; font-size: 0.92em; }
a.noteref { text-decoration: none; border-bottom: 1px dotted #000; color: inherit; }
table { width: 100%; border-collapse: collapse; margin: 0.6em 0; font-size: 0.86em; }
th, td { border: 1px solid #000; padding: 0.25em 0.35em; text-align: left; vertical-align: top; }
th { background: #e8e8e8; }
.footnotes { margin-top: 1.4em; border-top: 1px dashed #666; padding-top: 0.5em; font-size: 0.85em; }
aside { margin-bottom: 0.35em; }
"""

POS_SPACY_MAP = {
    "NOUN": "noun", "VERB": "verb", "AUX": "verb", "ADJ": "adj",
    "ADV": "adv", "ADP": "prep", "SCONJ": "conj", "CCONJ": "conj",
    "PRON": "pron", "DET": "det", "NUM": "num", "INTJ": "intj", "PART": "part",
}

ARTICLE_MARK = {"m": "der ■ ", "f": "die ● ", "n": "das ▲ ", "pl": "die (Pl.) "}
SUB_CONJS = {"weil", "dass", "daß", "obwohl", "obgleich", "während", "als", "wenn", "ob", "nachdem", "bevor", "sobald", "damit"}


def load_lexicon():
    by_lp = {}
    by_l = {}
    with open(LEX_PATH, "r", encoding="utf-8") as f:
        for line in f:
            e = json.loads(line)
            k = (e["lemma"], e["pos"])
            by_lp[k] = e
            prev = by_l.get(e["lemma"])
            if prev is None or (e["rank"] or 9999999) < (prev["rank"] or 9999999):
                by_l[e["lemma"]] = e
    return by_lp, by_l


def lookup_lex(by_lp, by_l, lemma, spacy_pos):
    pos = POS_SPACY_MAP.get(spacy_pos, "other")
    return by_lp.get((lemma, pos)) or by_l.get(lemma) or by_l.get(lemma.lower())


def strip_gutenberg(text: str) -> str:
    text = text.replace("\r\n", "\n")
    m_start = re.search(r"\*\*\*\s*START OF (?:THE|THIS) PROJECT GUTENBERG EBOOK.*?\*\*\*", text, re.I)
    if m_start:
        text = text[m_start.end():]
    m_end = re.search(r"\*\*\*\s*END OF (?:THE|THIS) PROJECT GUTENBERG EBOOK", text, re.I)
    if m_end:
        text = text[:m_end.start()]
    return text.strip()


def split_paragraphs(block: str):
    raw_paras = re.split(r"\n\s*\n+", block.strip())
    out = []
    for p in raw_paras:
        p = re.sub(r"-\n(\w)", r"\1", p)
        p = re.sub(r"\s+", " ", p).strip()
        if len(p) >= 15 and not p.startswith("Produced by") and not p.startswith("End of "):
            out.append(p)
    return out


def extract_books():
    books = []

    # 1. Grimms Märchen (A2)
    grimm_data = json.loads((TEXTS_DIR / "grimm_tales.json").read_text(encoding="utf-8"))
    books.append({
        "filename": "01_A2_Grimm_Maerchen.epub",
        "title": "Grimms Märchen (Auswahl — A2)",
        "author": "Brüder Grimm",
        "level": "A2",
        "threshold": 1200,
        "bio_vi": "Anh em nhà Grimm (Jacob & Wilhelm Grimm) sưu tầm bộ truyện cổ tích dân gian Đức nổi tiếng thế giới. Văn phong giàu hình ảnh, câu ngắn, cấu trúc lặp lại — cực kỳ phù hợp để người học trình độ A2 làm quen với thì quá khứ kể chuyện (Präteritum).",
        "chapters": [
            {
                "title": t["title"],
                "intro_vi": f"Truyện cổ tích kinh điển \"{t['title']}\" của anh em nhà Grimm — luyện đọc thì Präteritum và từ vựng sinh hoạt hằng ngày.",
                "paragraphs": t["paragraphs"],
            }
            for t in grimm_data
        ],
    })

    # 2. Hebel — Kalendergeschichten (A2-B1)
    hebel_raw = strip_gutenberg((TEXTS_DIR / "hebel.txt").read_text(encoding="utf-8"))
    hebel_targets = [
        ("Kannitverstan", "Câu chuyện nổi tiếng nhất của Hebel: một chàng thợ thủ công Đức đến Amsterdam và hiểu nhầm câu 'Kannitverstan' (Tôi không hiểu) thành tên một triệu phú."),
        ("Unverhofftes Wiedersehen", "Kiệt tác truyện ngắn về tình yêu chung thủy kéo dài 50 năm giữa cô dâu trẻ và người thợ mỏ mất tích trong hầm mỏ Falun."),
        ("Die gute Mutter", "Câu chuyện cảm động về tình mẫu tử trong một mùa đông khắc nghiệt."),
        ("Das wohlfeile Mittagessen", "Một mẩu chuyện hóm hỉnh, sắc sảo về bữa trưa giá rẻ và sự thông minh đời thường."),
        ("Der kluge Richter", "Vị thẩm phán thông minh phân xử một vụ tranh chấp tiền bạc đầy bất ngờ."),
        ("Der geheilte Patient", "Một người đàn ông giàu có bị bệnh 'thừa mứa' được bác sĩ chữa khỏi bằng cách cực kỳ độc đáo."),
    ]
    hebel_chs = []
    # Find each story heading in hebel_raw
    lines = hebel_raw.splitlines()
    for stitle, intro in hebel_targets:
        pat = re.compile(rf"^\s*{re.escape(stitle)}\s*$", re.M)
        matches = list(pat.finditer(hebel_raw))
        if not matches:
            continue
        # Pick last match (skip table of contents)
        m = matches[-1]
        start = m.end()
        # End at next blank-line + short capitalized title line after at least 800 chars
        rest = hebel_raw[start:start + 12000]
        # Find next story break (3+ newlines)
        m_next = re.search(r"\n{4,}", rest)
        chunk = rest[:m_next.start()] if m_next else rest[:4500]
        paras = split_paragraphs(chunk)
        if paras:
            hebel_chs.append({"title": stitle, "intro_vi": intro, "paragraphs": paras[:25]})
    if hebel_chs:
        books.append({
            "filename": "02_A2-B1_Hebel_Kalendergeschichten.epub",
            "title": "Kalendergeschichten (Auswahl — A2–B1)",
            "author": "Johann Peter Hebel",
            "level": "A2–B1",
            "threshold": 1500,
            "bio_vi": "Johann Peter Hebel (1760–1826) là bậc thầy truyện ngắn lịch (Kalendergeschichten) của văn học Đức. Truyện ngắn gọn, hài hước, câu văn mạch lạc — cầu nối hoàn hảo từ A2 lên B1.",
            "chapters": hebel_chs,
        })

    # 3. Storm — Immensee (B1)
    imm_raw = strip_gutenberg((TEXTS_DIR / "immensee.txt").read_text(encoding="utf-8"))
    imm_headings = [
        ("Der Alte", "Mở đầu truyện: một ông lão trở về căn phòng yên tĩnh lúc hoàng hôn, ký ức tuổi trẻ ùa về."),
        ("Die Kinder", "Tuổi thơ êm đềm của Reinhardt và Elisabeth bên những câu chuyện cổ tích."),
        ("Im Walde", "Chuyến đi hái dâu rừng của nhóm bạn trẻ — lần đầu Reinhardt và Elisabeth lạc nhau trong rừng."),
        ("Da stand das Kind am Wege", "Đêm Giáng sinh nơi thành phố đại học và nỗi nhớ nhà của Reinhardt."),
        ("Daheim", "Reinhardt trở về quê nghỉ lễ Phục sinh và nhận ra sự thay đổi trong gia đình Elisabeth."),
        ("Ein Brief", "Bức thư từ mẹ báo tin bất ngờ làm thay đổi hoàn toàn cuộc đời Reinhardt."),
        ("Immensee", "Chuyến thăm điền trang Immensee nhiều năm sau — cuộc gặp lại đầy day dứt."),
        ("Meine Mutter hat's gewollt", "Bữa tối và khúc hát dân gian chạm vào nỗi lòng thầm kín của hai người."),
        ("Elisabeth", "Cuộc dạo bước cuối cùng bên hồ hoa súng trước khi Reinhardt ra đi mãi mãi."),
    ]
    imm_chs = []
    positions = []
    for h, intro in imm_headings:
        m = re.search(rf"\n\s*{re.escape(h)}\s*\n", imm_raw)
        if m:
            positions.append((m.start(), m.end(), h, intro))
    positions.sort()
    for i, (st, en, h, intro) in enumerate(positions):
        nxt = positions[i + 1][0] if i + 1 < len(positions) else len(imm_raw)
        paras = split_paragraphs(imm_raw[en:nxt])
        if paras:
            imm_chs.append({"title": h, "intro_vi": intro, "paragraphs": paras})
    if imm_chs:
        books.append({
            "filename": "03_B1_Storm_Immensee.epub",
            "title": "Immensee (B1)",
            "author": "Theodor Storm",
            "level": "B1",
            "threshold": 2000,
            "bio_vi": "Theodor Storm (1817–1888) là nhà văn hiện thực trữ tình nổi tiếng của miền Bắc nước Đức. Tiểu thuyết ngắn 'Immensee' giàu chất thơ, ngôn ngữ trong sáng — tác phẩm kinh điển được dùng rộng rãi cho trình độ B1.",
            "chapters": imm_chs,
        })

    # 4. Kafka — Die Verwandlung (B1-B2)
    kaf_raw = strip_gutenberg((TEXTS_DIR / "verwandlung.txt").read_text(encoding="utf-8"))
    m_i = re.search(r"\n\s*I\.?\s*\n", kaf_raw)
    m_ii = re.search(r"\n\s*II\.?\s*\n", kaf_raw)
    m_iii = re.search(r"\n\s*III\.?\s*\n", kaf_raw)
    kaf_chs = []
    if m_i and m_ii and m_iii:
        parts = [
            ("Teil I — Biến hình buổi sáng", "Gregor Samsa tỉnh dậy và bàng hoàng nhận ra mình đã biến thành một con côn trùng khổng lồ, trong khi gia đình và viên quản lý đang gõ cửa.", kaf_raw[m_i.end():m_ii.start()]),
            ("Teil II — Cuộc sống sau cánh cửa", "Gregor dần thích nghi với cơ thể mới; em gái Grete chăm sóc anh, nhưng gánh nặng kinh tế khiến thái độ gia đình bắt đầu thay đổi.", kaf_raw[m_ii.end():m_iii.start()]),
            ("Teil III — Đoạn kết lặng lẽ", "Gia đình Samsa cho thuê phòng để trang trải cuộc sống; sự tồn tại của Gregor trở thành gánh nặng không thể dung hòa.", kaf_raw[m_iii.end():]),
        ]
        for t, intro, chunk in parts:
            kaf_chs.append({"title": t, "intro_vi": intro, "paragraphs": split_paragraphs(chunk)})
    if kaf_chs:
        books.append({
            "filename": "04_B1-B2_Kafka_Die_Verwandlung.epub",
            "title": "Die Verwandlung (B1–B2)",
            "author": "Franz Kafka",
            "level": "B1–B2",
            "threshold": 2500,
            "bio_vi": "Franz Kafka (1883–1924) là một trong những nhà văn tiếng Đức vĩ đại nhất thế kỷ 20. 'Die Verwandlung' (Hóa thân) có câu văn sắc lạnh, hiện đại, cấu trúc mệnh đề phụ chặt chẽ — tuyệt vời để luyện từ B1 lên B2.",
            "chapters": kaf_chs,
        })

    # 5. E.T.A. Hoffmann — Der Sandmann (B2)
    sand_raw = strip_gutenberg((TEXTS_DIR / "sandmann.txt").read_text(encoding="utf-8"))
    sm_matches = list(re.finditer(r"^\s*Der Sandmann\s*$", sand_raw, re.M))
    end_matches = list(re.finditer(r"^\s*Ignaz Denner\s*$", sand_raw, re.M))
    if sm_matches and end_matches and end_matches[-1].start() > sm_matches[-1].end():
        sm_text = sand_raw[sm_matches[-1].end():end_matches[-1].start()]
        paras = split_paragraphs(sm_text)
        if len(paras) >= 8:
            q = max(1, len(paras) // 4)
            sm_chs = [
                {"title": "Teil 1 — Những bức thư đầu tiên", "intro_vi": "Nathanael viết thư cho Lothar kể lại nỗi ám ảnh tuổi thơ về 'Ông Kẹ' (Der Sandmann) và gã luật sư Coppelius.", "paragraphs": paras[:q]},
                {"title": "Teil 2 — Lời hồi đáp của Clara", "intro_vi": "Clara khuyên Nathanael giữ lý trí, nhưng bóng ma quá khứ vẫn không buông tha chàng sinh viên.", "paragraphs": paras[q:2*q]},
                {"title": "Teil 3 — Nàng Olimpia bí ẩn", "intro_vi": "Nathanael say mê Olimpia — con gái của giáo sư Spalanzani — dù mọi người xung quanh thấy nàng thật kỳ lạ.", "paragraphs": paras[2*q:3*q]},
                {"title": "Teil 4 — Sự thật rợn người", "intro_vi": "Bí mật về Olimpia bị phơi bày, đẩy câu chuyện tới cao trào tâm lý dữ dội bậc nhất văn học Lãng mạn Đức.", "paragraphs": paras[3*q:]},
            ]
            books.append({
                "filename": "05_B2_Hoffmann_Der_Sandmann.epub",
                "title": "Der Sandmann (B2)",
                "author": "E. T. A. Hoffmann",
                "level": "B2",
                "threshold": 3200,
                "bio_vi": "E. T. A. Hoffmann (1776–1822) là đỉnh cao của văn học Lãng mạn đen (Schwarze Romantik) Đức. 'Der Sandmann' giàu từ vựng tâm lý và cấu trúc câu phức B2.",
                "chapters": sm_chs,
            })

    # 6. Marcus Aurelius — Selbstbetrachtungen (Meditations, B2)
    med_path = TEXTS_DIR / "selbstbetrachtungen.txt"
    if med_path.exists():
        med_raw = strip_gutenberg(med_path.read_text(encoding="utf-8"))
        med_books = [
            ("Erstes Buch", "Quyển 1 — Lòng biết ơn: Marcus Aurelius ghi lại những đức tính ông học được từ ông nội, cha mẹ, thầy cô và các triết gia Khắc kỷ."),
            ("Zweites Buch", "Quyển 2 — Viết bên sông Gran: suy ngẫm về bổn phận mỗi sáng thức dậy, sự ngắn ngủi của đời người và cách giữ tâm trí bất động."),
            ("Drittes Buch", "Quyển 3 — Viết tại Carnuntum: tập trung vào hiện tại, đừng để tâm trí lang thang vào những chuyện phù phiếm."),
            ("Viertes Buch", "Quyển 4 — Thành trì nội tâm: tìm sự bình an ngay bên trong chính mình, chấp nhận quy luật biến đổi của tự nhiên."),
            ("Fünftes Buch", "Quyển 5 — Bổn phận con người: vượt qua sự lười biếng buổi sáng, sống hòa hợp với lý trí và cộng đồng."),
            ("Sechstes Buch", "Quyển 6 — Lý trí và công bằng: phân tích sự vật đúng bản chất để không bị ảo tưởng hay phán xét chi phối."),
            ("Siebentes Buch", "Quyển 7 — Dũng cảm và tự chủ: đối diện với nghịch cảnh, giữ lòng nhân ái ngay cả khi người khác cư xử sai trái."),
            ("Achtes Buch", "Quyển 8 — Tự do đích thực: nhận rõ điều gì nằm trong tầm kiểm soát của ta và điều gì không."),
            ("Neuntes Buch", "Quyển 9 — Cộng đồng và thời gian: mọi con người sinh ra để hỗ trợ nhau; đừng lo âu về tương lai."),
            ("Zehntes Buch", "Quyển 10 — Hòa hợp với vũ trụ: đón nhận mọi biến cố như một phần tất yếu của tự nhiên."),
            ("Elftes Buch", "Quyển 11 — Tính nhất quán của tâm hồn: chín phương thuốc Khắc kỷ chống lại cơn giận dữ."),
            ("Zwölftes Buch", "Quyển 12 — Khép lại hành trình: nhìn đời từ trên cao, sống ngay thẳng từng ngày như thể đó là ngày cuối cùng."),
        ]
        m_pos = []
        for h, intro in med_books:
            m = re.search(rf"^\s*{re.escape(h)}\s*$", med_raw, re.M)
            if m:
                m_pos.append((m.start(), m.end(), h, intro))
        m_pos.sort()
        med_chs = []
        for i, (st, en, h, intro) in enumerate(m_pos):
            nxt = m_pos[i + 1][0] if i + 1 < len(m_pos) else len(med_raw)
            paras = split_paragraphs(med_raw[en:nxt])
            if paras:
                med_chs.append({"title": h, "intro_vi": intro, "paragraphs": paras})
        if med_chs:
            books.append({
                "filename": "06_B2_Marc_Aurel_Selbstbetrachtungen.epub",
                "title": "Selbstbetrachtungen — Meditations (B2)",
                "author": "Marcus Aurelius (Marc Aurel)",
                "level": "B2",
                "threshold": 2800,
                "bio_vi": "Marcus Aurelius (121–180 SCN) là Hoàng đế La Mã và là đại diện tiêu biểu của triết học Khắc kỷ (Stoizismus). 'Selbstbetrachtungen' (Suy tưởng / Meditations) gồm 12 quyển nhật ký ngắn gọn, súc tích — rất hợp đọc mỗi ngày 3–5 đoạn trên Kindle để luyện tiếng Đức B2 cùng tư duy sâu sắc.",
                "chapters": med_chs,
            })

    return books


def format_vocab_note(tok_text, entry, extra_gram=""):
    lem = entry["lemma"]
    pos = entry["pos"]
    head = lem
    if pos == "noun":
        head = f"{ARTICLE_MARK.get(entry['gender'], '')}{lem}"
        if entry.get("plural"):
            head += f" (Pl. {entry['plural']})"
    elif pos == "verb":
        v = entry.get("verb") or {}
        vp = [p for p in (v.get("praet"), v.get("partizip2")) if p]
        if vp:
            aux = v.get("aux") or "haben"
            head += f" ({', '.join(vp)}; {aux})"
    elif pos == "prep" and entry.get("prep_case"):
        head += f" (+{entry['prep_case']})"

    vi = "; ".join(entry.get("vi") or [])
    en = "; ".join(entry.get("en") or [])
    meaning = f"<b>{html.escape(vi)}</b>" if vi else ""
    if en:
        meaning += (f" · <i>{html.escape(en)}</i>" if meaning else f"<i>{html.escape(en)}</i>")

    base = f"<b>{html.escape(tok_text)}</b> → {html.escape(head)}"
    if meaning:
        base += f" — {meaning}"
    if extra_gram:
        base += f"<br/><small>📌 {html.escape(extra_gram)}</small>"
    return base


def annotate_chapter(nlp, ch, by_lp, by_l, threshold, ch_idx):
    seen_lemmas = set()
    gram_counts = Counter()
    gram_examples = {}  # gram_key -> (label, sentence_text)
    footnotes = []
    vocab_rows = []  # (word, lemma_disp, vi, en)
    out_paras = []
    fn_num = 0

    for para in ch["paragraphs"]:
        doc = nlp(para)
        # Pre-index separable verb prefixes (dep == 'svp') -> head verb index
        svp_map = {}
        for tok in doc:
            if tok.dep_ == "svp" and tok.head.pos_ == "VERB":
                svp_map[tok.head.i] = tok.text

        pieces = []
        for tok in doc:
            txt = tok.text
            ws = tok.whitespace_
            if not tok.is_alpha or len(txt) < 3:
                pieces.append(html.escape(txt) + ws)
                continue

            # Reconstruct separable verb infinitive if svp present
            svp_pref = svp_map.get(tok.i)
            lemma = tok.lemma_
            gram_note = ""
            gram_key = None

            if svp_pref:
                cand_lem = (svp_pref.lower() + lemma.lower())
                if cand_lem in by_l:
                    lemma = cand_lem
                gram_note = f"Động từ tách được ({svp_pref}|{tok.lemma_}): tiền tố '{svp_pref}' tách ra đứng cuối câu."
                gram_key = "Động từ tách được (Trennbare Verben)"
            else:
                morph = tok.morph
                mood = morph.get("Mood")
                tense = morph.get("Tense")
                if tok.pos_ in ("VERB", "AUX"):
                    if "Sub" in mood:
                        if "Past" in tense:
                            gram_note = f"Konjunktiv II (giả định / điều kiện không có thật) của '{lemma}'."
                            gram_key = "Konjunktiv II (Thức giả định)"
                        else:
                            gram_note = f"Konjunktiv I (tường thuật gián tiếp) của '{lemma}'."
                            gram_key = "Konjunktiv I (Tường thuật gián tiếp)"
                    elif "Past" in tense and tok.pos_ == "VERB":
                        entry_v = lookup_lex(by_lp, by_l, lemma, "VERB")
                        if entry_v and (entry_v.get("verb") or {}).get("irregular"):
                            gram_note = f"Präteritum bất quy tắc (quá khứ đơn kể chuyện) của '{lemma}'."
                            gram_key = "Präteritum bất quy tắc (Văn kể chuyện)"
                elif tok.lower_ in SUB_CONJS and tok.pos_ == "SCONJ":
                    gram_note = f"Liên từ phụ thuộc '{txt}': đẩy động từ chia xuống CUỐI mệnh đề phụ (Nebensatz)."
                    gram_key = "Mệnh đề phụ (Nebensatz — động từ cuối câu)"

            entry = lookup_lex(by_lp, by_l, lemma, tok.pos_)
            need_vocab = (
                entry is not None
                and entry.get("rank") is not None
                and entry["rank"] > threshold
                and (entry.get("vi") or entry.get("en"))
                and entry["lemma"] not in seen_lemmas
            )
            need_gram = bool(gram_note) and gram_counts[gram_key] < 3

            if need_vocab or need_gram:
                fn_num += 1
                fid = f"fn_{ch_idx}_{fn_num}"
                if need_vocab:
                    seen_lemmas.add(entry["lemma"])
                    fn_html = format_vocab_note(txt, entry, gram_note if need_gram else "")
                    lem_disp = f"{ARTICLE_MARK.get(entry['gender'], '')}{entry['lemma']}" if entry["pos"] == "noun" else entry["lemma"]
                    vocab_rows.append((
                        txt, lem_disp,
                        ", ".join((entry.get("vi") or [])[:2]),
                        ", ".join((entry.get("en") or [])[:2]),
                    ))
                else:
                    if entry:
                        fn_html = format_vocab_note(txt, entry, gram_note)
                    else:
                        fn_html = f"<b>{html.escape(txt)}</b> — {html.escape(gram_note)}"

                if need_gram:
                    gram_counts[gram_key] += 1
                    if gram_key not in gram_examples:
                        sent = tok.sent.text.strip()
                        if len(sent) > 160:
                            sent = sent[:157] + "…"
                        gram_examples[gram_key] = sent

                footnotes.append((fid, fn_html))
                pieces.append(f'<a epub:type="noteref" class="noteref" href="#{fid}">{html.escape(txt)}</a>{ws}')
            else:
                pieces.append(html.escape(txt) + ws)

        out_paras.append("".join(pieces))

    return out_paras, footnotes, vocab_rows, gram_examples


def write_book_epub(book, nlp, by_lp, by_l):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / book["filename"]
    uid = f"kindle-deutsch-{out_path.stem}"
    total_words = sum(len(p.split()) for ch in book["chapters"] for p in ch["paragraphs"])
    est_min = max(10, total_words // 120)

    total_fns = 0
    with zipfile.ZipFile(out_path, "w") as zf:
        zf.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        zf.writestr("META-INF/container.xml", """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>""", compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/style.css", CSS, compress_type=zipfile.ZIP_DEFLATED)

        cover = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="de" lang="de">
<head><meta charset="UTF-8"/><title>{html.escape(book['title'])}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
<h1>{html.escape(book['title'])}</h1>
<p class="meta">Tác giả: <b>{html.escape(book['author'])}</b> · Trình độ: <b>{html.escape(book['level'])}</b> · ~{total_words:,} từ (~{est_min} phút đọc)</p>
<div class="box">
<p><b>Về tác phẩm:</b> {html.escape(book['bio_vi'])}</p>
<p><b>Cách đọc hiệu quả trên Kindle / KOReader:</b></p>
<ul>
<li><b>Chạm nhẹ</b> vào từ có gạch chấm dưới để mở popup nghĩa Việt–Anh &amp; giải thích ngữ pháp (bật <i>Settings → Document → Show footnotes in popup</i>).</li>
<li><b>Nhấn giữ</b> bất kỳ từ nào để tra từ điển <i>Deutsch-Việt Lernwörterbuch</i> và thêm vào <i>Vocabulary Builder</i>.</li>
<li><b>Bôi đen cả câu</b> → chọn <i>AI Assistant → Ngữ pháp DE</i> nếu gặp câu dài khó hiểu.</li>
</ul>
</div>
</body>
</html>"""
        zf.writestr("OEBPS/cover.xhtml", cover, compress_type=zipfile.ZIP_DEFLATED)

        manifest = [
            '<item id="css" href="style.css" media-type="text/css"/>',
            '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
            '<item id="cover" href="cover.xhtml" media-type="application/xhtml+xml"/>',
        ]
        spine = ['<itemref idref="cover"/>', '<itemref idref="nav"/>']
        nav_items = []

        for idx, ch in enumerate(book["chapters"], start=1):
            paras_html, footnotes, vocab_rows, gram_examples = annotate_chapter(
                nlp, ch, by_lp, by_l, book["threshold"], idx
            )
            total_fns += len(footnotes)
            fname = f"ch_{idx:02d}.xhtml"
            cid = f"ch_{idx:02d}"

            pre_vocab = ""
            if vocab_rows:
                top_pre = vocab_rows[:12]
                items = "".join(
                    f"<li><b>{html.escape(lem)}</b>: {html.escape(vi or en)}</li>"
                    for _, lem, vi, en in top_pre
                )
                pre_vocab = f'<div class="box"><b>Wortschatz trước khi đọc ({len(top_pre)} từ khóa):</b><ul>{items}</ul></div>'

            post_vocab = ""
            if vocab_rows:
                rows_html = "".join(
                    f"<tr><td><b>{html.escape(lem)}</b></td><td>{html.escape(vi)}</td><td>{html.escape(en)}</td></tr>"
                    for _, lem, vi, en in vocab_rows[:80]
                )
                post_vocab = f'<h2>Wortschatz trong chương ({len(vocab_rows)} từ)</h2><table><tr><th>Từ gốc</th><th>Tiếng Việt</th><th>English</th></tr>{rows_html}</table>'

            gram_box = ""
            if gram_examples:
                g_items = "".join(
                    f"<li><b>{html.escape(gk)}</b>: <i>„{html.escape(ex)}“</i></li>"
                    for gk, ex in gram_examples.items()
                )
                gram_box = f'<div class="box"><b>Grammatik im Kapitel (Điểm ngữ pháp nổi bật):</b><ul>{g_items}</ul></div>'

            fn_section = ""
            if footnotes:
                asides = "\n".join(
                    f'<aside epub:type="footnote" id="{fid}"><p>{fhtml}</p></aside>'
                    for fid, fhtml in footnotes
                )
                fn_section = f'<section class="footnotes"><h2>Chú thích (Popups)</h2>{asides}</section>'

            body_paras = "\n".join(f"<p>{p}</p>" for p in paras_html)
            xhtml = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="de" lang="de">
<head><meta charset="UTF-8"/><title>{html.escape(ch['title'])}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
<h1>{html.escape(ch['title'])}</h1>
<div class="box"><b>Giới thiệu chương:</b> {html.escape(ch['intro_vi'])}</div>
{pre_vocab}
{body_paras}
{gram_box}
{post_vocab}
{fn_section}
</body>
</html>"""
            zf.writestr(f"OEBPS/{fname}", xhtml, compress_type=zipfile.ZIP_DEFLATED)
            manifest.append(f'<item id="{cid}" href="{fname}" media-type="application/xhtml+xml"/>')
            spine.append(f'<itemref idref="{cid}"/>')
            nav_items.append(f'<li><a href="{fname}">{html.escape(ch["title"])}</a></li>')

        nav_xhtml = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="de" lang="de">
<head><meta charset="UTF-8"/><title>Inhaltsverzeichnis</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body><nav epub:type="toc" id="toc"><h1>Mục lục</h1><ol>{''.join(nav_items)}</ol></nav></body>
</html>"""
        zf.writestr("OEBPS/nav.xhtml", nav_xhtml, compress_type=zipfile.ZIP_DEFLATED)

        opf = f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="uid">{uid}</dc:identifier>
    <dc:title>{html.escape(book['title'])}</dc:title>
    <dc:language>de</dc:language>
    <dc:creator>{html.escape(book['author'])}</dc:creator>
    <meta property="dcterms:modified">2026-12-22T08:00:00Z</meta>
  </metadata>
  <manifest>
    {chr(10).join('    ' + m for m in manifest)}
  </manifest>
  <spine>
    {chr(10).join('    ' + s for s in spine)}
  </spine>
</package>"""
        zf.writestr("OEBPS/content.opf", opf, compress_type=zipfile.ZIP_DEFLATED)

    res = subprocess.run(["java", "-jar", str(EPUBCHECK), str(out_path)], capture_output=True, text=True)
    msgs = [l for l in (res.stdout + "\n" + res.stderr).splitlines() if "Messages:" in l or "ERROR" in l]
    print(f"Built {out_path.name}: {len(book['chapters'])} chs, {total_words} words, {total_fns} footnotes, {out_path.stat().st_size//1024} KB | {' | '.join(msgs[-2:])}", flush=True)


def main():
    import sys
    filt = sys.argv[1].lower() if len(sys.argv) > 1 else None
    print("Loading spaCy de_core_news_md and lexicon...", flush=True)
    nlp = spacy.load("de_core_news_md", disable=["ner"])
    by_lp, by_l = load_lexicon()
    books = extract_books()
    for b in books:
        if filt and filt not in b["filename"].lower():
            continue
        write_book_epub(b, nlp, by_lp, by_l)
    print("All books built!", flush=True)


if __name__ == "__main__":
    main()
