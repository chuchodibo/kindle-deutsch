#!/usr/bin/env python3
"""
Build German-Vietnamese-English lexicon, compact on-device gloss table,
and custom StarDict dictionary for KOReader (Deutsch-Việt Lernwörterbuch).
"""
import gzip
import html
import json
import os
import re
import struct
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path("/home/antigravity/kindle-deutsch")
CACHE = ROOT / "data/cache"
LEX_DIR = ROOT / "data/lexicon"
MANUAL_DIR = LEX_DIR / "vi_manual"
DICT_OUT = ROOT / "dist/kindle/koreader/data/dict/Deutsch-Viet-Lernwoerterbuch"

POS_MAP = {
    "noun": "noun",
    "verb": "verb",
    "adj": "adj",
    "adv": "adv",
    "prep": "prep",
    "postp": "prep",
    "conj": "conj",
    "pron": "pron",
    "det": "det",
    "article": "det",
    "num": "num",
    "intj": "intj",
    "particle": "part",
    "name": "other",
    "phrase": "other",
    "proverb": "other",
    "abbrev": "other",
}

KNOWN_PREP_CASE = {
    # Akkusativ
    "bis": "Akk", "durch": "Akk", "für": "Akk", "gegen": "Akk",
    "ohne": "Akk", "um": "Akk", "wider": "Akk", "entlang": "Akk",
    # Dativ
    "aus": "Dat", "außer": "Dat", "bei": "Dat", "dank": "Dat/Gen",
    "entgegen": "Dat", "entsprechend": "Dat", "gegenüber": "Dat",
    "gemäß": "Dat", "mit": "Dat", "nach": "Dat", "nebst": "Dat",
    "samt": "Dat", "seit": "Dat", "von": "Dat", "zu": "Dat", "zufolge": "Dat",
    # Wechselpräpositionen
    "an": "Akk/Dat", "auf": "Akk/Dat", "hinter": "Akk/Dat", "in": "Akk/Dat",
    "neben": "Akk/Dat", "über": "Akk/Dat", "unter": "Akk/Dat",
    "vor": "Akk/Dat", "zwischen": "Akk/Dat",
    # Genitiv
    "abseits": "Gen", "angesichts": "Gen", "anhand": "Gen", "anlässlich": "Gen",
    "anstatt": "Gen", "anstelle": "Gen", "aufgrund": "Gen", "außerhalb": "Gen",
    "bezüglich": "Gen", "diesseits": "Gen", "halber": "Gen", "hinsichtlich": "Gen",
    "infolge": "Gen", "inklusive": "Gen", "innerhalb": "Gen", "inmitten": "Gen",
    "jenseits": "Gen", "kraft": "Gen", "längs": "Gen", "laut": "Dat/Gen",
    "mangels": "Gen", "mittels": "Gen", "oberhalb": "Gen", "seitens": "Gen",
    "statt": "Gen", "trotz": "Gen", "um ... willen": "Gen", "ungeachtet": "Gen",
    "unterhalb": "Gen", "unweit": "Gen", "während": "Gen", "wegen": "Gen",
    "zugunsten": "Gen", "zwecks": "Gen",
}

SEPARABLE_PREFIXES = (
    "zurück", "zusammen", "auseinander", "gegenüber", "hinterher", "hinunter",
    "hinauf", "hinaus", "hinein", "herunter", "herauf", "heraus", "herein",
    "vorbei", "voraus", "weiter", "wieder", "nieder", "entlang", "entgegen",
    "empor", "statt", "teil", "fest", "fern", "frei", "fort", "heim", "hoch",
    "nach", "raus", "rein", "über", "unter", "durch", "her", "hin", "los",
    "mit", "vor", "weg", "auf", "aus", "bei", "ein", "ab", "an", "um", "zu",
)

BAD_FORM_TAGS = {"table-tags", "inflection-template", "class", "error-unknown-tag"}


def clean_gloss(g: str) -> str:
    g = re.sub(r"\s+", " ", g).strip()
    g = re.sub(r"\([^)]{35,}\)", "", g).strip()
    g = g.strip(" ;,.")
    if len(g) > 90:
        g = g[:87].rsplit(" ", 1)[0] + "…"
    return g


def is_form_of_only(obj: dict) -> bool:
    senses = obj.get("senses") or []
    if not senses:
        return True
    non_form = 0
    for s in senses:
        tags = set(s.get("tags") or [])
        if "form-of" in tags or "alt-of" in tags:
            continue
        if s.get("form_of") or s.get("alt_of"):
            continue
        glosses = s.get("glosses") or []
        if any(glosses):
            non_form += 1
    return non_form == 0


def format_tags_de(tags: list) -> str:
    t = set(tags)
    parts = []
    if "past" in t and "participle" in t:
        return "Partizip II"
    if "present" in t and "participle" in t:
        return "Partizip I"
    if "past" in t or "preterite" in t:
        if "subjunctive-ii" in t or "subjunctive" in t:
            parts.append("Konjunktiv II")
        else:
            parts.append("Präteritum")
    elif "subjunctive-ii" in t:
        parts.append("Konjunktiv II")
    elif "subjunctive-i" in t:
        parts.append("Konjunktiv I")
    elif "imperative" in t:
        parts.append("Imperativ")
    elif "present" in t:
        parts.append("Präsens")

    if "comparative" in t:
        parts.append("Komparativ")
    elif "superlative" in t:
        parts.append("Superlativ")

    for k, label in [("nominative", "Nom"), ("accusative", "Akk"), ("dative", "Dat"), ("genitive", "Gen")]:
        if k in t:
            parts.append(label)
            break

    if "plural" in t:
        parts.append("Pl")
    elif "singular" in t:
        if any(p in t for p in ("first-person", "second-person", "third-person")):
            if "first-person" in t:
                parts.append("1.Sg")
            elif "second-person" in t:
                parts.append("2.Sg")
            elif "third-person" in t:
                parts.append("3.Sg")
    return " ".join(parts)


def parse_german_wiktionary():
    print("[1/6] Parsing kaikki.org-dictionary-German.jsonl.gz...", flush=True)
    path = CACHE / "kaikki.org-dictionary-German.jsonl.gz"
    lemmas = {}  # (lemma, pos) -> dict
    forms_map = defaultdict(set)  # form -> set of (lemma, pos, tag_str)

    count = 0
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            count += 1
            if count % 100000 == 0:
                print(f"   ... {count} entries", flush=True)
            try:
                obj = json.loads(line)
            except Exception:
                continue

            word = (obj.get("word") or "").strip()
            if not word or len(word) > 60 or any(c in word for c in "\t\n\r"):
                continue
            raw_pos = obj.get("pos") or "other"
            pos = POS_MAP.get(raw_pos, "other")

            # Collect form_of mappings even if it's a form-only entry
            if is_form_of_only(obj):
                for s in obj.get("senses") or []:
                    for fo in (s.get("form_of") or []):
                        base = (fo.get("word") or "").strip()
                        if base and base != word:
                            tstr = format_tags_de(s.get("tags") or [])
                            forms_map[word].add((base, pos, tstr))
                continue

            # Skip proper names unless needed (keep as other but low priority)
            if raw_pos == "name":
                continue

            key = (word, pos)
            entry = lemmas.get(key)
            if entry is None:
                entry = {
                    "lemma": word,
                    "pos": pos,
                    "gender": None,
                    "plural": None,
                    "genitive": None,
                    "verb": None,
                    "prep_case": KNOWN_PREP_CASE.get(word.lower()) if pos == "prep" else None,
                    "en": [],
                    "vi": [],
                    "vi_src": None,
                    "rank": None,
                    "level": "C2",
                }
                lemmas[key] = entry

            # Extract English glosses
            for s in obj.get("senses") or []:
                tags = set(s.get("tags") or [])
                if "form-of" in tags or "alt-of" in tags or "obsolete" in tags or "archaic" in tags:
                    continue
                for g in (s.get("glosses") or [])[:1]:
                    cg = clean_gloss(g)
                    if cg and cg not in entry["en"] and len(entry["en"]) < 3:
                        entry["en"].append(cg)

            # Extract gender for nouns
            if pos == "noun" and not entry["gender"]:
                g_tags = set()
                for ht in obj.get("head_templates") or []:
                    exp = ht.get("expansion") or ""
                    if " m " in exp or exp.endswith(" m") or " m," in exp:
                        g_tags.add("m")
                    if " f " in exp or exp.endswith(" f") or " f," in exp:
                        g_tags.add("f")
                    if " n " in exp or exp.endswith(" n") or " n," in exp:
                        g_tags.add("n")
                    if " pl " in exp or " plural" in exp:
                        g_tags.add("pl")
                for fm in obj.get("forms") or []:
                    ft = set(fm.get("tags") or [])
                    if "canonical" in ft:
                        if "masculine" in ft: g_tags.add("m")
                        if "feminine" in ft: g_tags.add("f")
                        if "neuter" in ft: g_tags.add("n")
                        if "plural" in ft: g_tags.add("pl")
                for s in obj.get("senses") or []:
                    st = set(s.get("tags") or [])
                    if "masculine" in st: g_tags.add("m")
                    if "feminine" in st: g_tags.add("f")
                    if "neuter" in st: g_tags.add("n")
                for g_choice in ("m", "f", "n", "pl"):
                    if g_choice in g_tags:
                        entry["gender"] = g_choice
                        break

            # Extract forms & verb principal parts
            v_info = entry["verb"]
            if pos == "verb" and v_info is None:
                v_info = {
                    "praes3": None, "praet": None, "partizip2": None,
                    "aux": "haben", "separable": False, "prefix": None,
                    "reflexive": False, "irregular": False,
                }
                entry["verb"] = v_info

            if pos == "verb":
                all_tags = set()
                for s in obj.get("senses") or []:
                    all_tags.update(s.get("tags") or [])
                if "reflexive" in all_tags:
                    v_info["reflexive"] = True

            forms_map[word].add((word, pos, ""))
            for fm in obj.get("forms") or []:
                fword = (fm.get("form") or "").strip()
                ftags = set(fm.get("tags") or [])
                if not fword or ftags & BAD_FORM_TAGS or fword in ("no-table-tags", "-"):
                    continue
                if pos == "noun":
                    if "plural" in ftags and not entry["plural"] and " " not in fword and "diminutive" not in ftags:
                        entry["plural"] = fword
                    if "genitive" in ftags and "plural" not in ftags and not entry["genitive"] and " " not in fword:
                        entry["genitive"] = fword
                elif pos == "verb":
                    if "auxiliary" in ftags:
                        if fword in ("sein", "haben"):
                            v_info["aux"] = fword
                        continue
                    if "present" in ftags and "third-person" in ftags and "singular" in ftags and "subjunctive" not in ftags and "subjunctive-i" not in ftags and "subjunctive-ii" not in ftags:
                        if not v_info["praes3"]:
                            v_info["praes3"] = fword
                    if ("past" in ftags or "preterite" in ftags) and "participle" not in ftags and "subjunctive" not in ftags and "subjunctive-ii" not in ftags:
                        if not v_info["praet"] and ("first-person" in ftags or "third-person" in ftags or ftags == {"past"}):
                            v_info["praet"] = fword
                    if "past" in ftags and "participle" in ftags:
                        if not v_info["partizip2"]:
                            v_info["partizip2"] = fword

                # Store single-word inflected forms for lookup
                if " " not in fword and len(fword) <= 60:
                    tstr = format_tags_de(ftags)
                    forms_map[fword].add((word, pos, tstr))
                elif pos == "verb" and " " in fword:
                    # Check separable verb e.g. "kommt an"
                    parts = fword.split()
                    if len(parts) == 2 and parts[1] in SEPARABLE_PREFIXES and word.startswith(parts[1]):
                        v_info["separable"] = True
                        v_info["prefix"] = parts[1]

            if pos == "verb" and v_info:
                # Detect separable from partizip2 containing 'ge' after prefix
                if not v_info["separable"] and v_info["partizip2"]:
                    p2 = v_info["partizip2"]
                    for pref in SEPARABLE_PREFIXES:
                        if word.startswith(pref) and p2.startswith(pref + "ge"):
                            v_info["separable"] = True
                            v_info["prefix"] = pref
                            break
                # Detect irregular verb
                if v_info["praet"]:
                    stem = v_info["praet"].split()[0]
                    if not stem.endswith("te"):
                        v_info["irregular"] = True

    print(f"   Loaded {len(lemmas)} lemmas, {len(forms_map)} unique surface forms.", flush=True)
    return lemmas, forms_map


def parse_vi_wiktionary():
    print("[2/6] Parsing vi-extract.jsonl.gz (direct DE->VI and EN->VI glosses)...", flush=True)
    path = CACHE / "vi-extract.jsonl.gz"
    vi_direct = defaultdict(list)  # (word, pos) -> list of vi glosses
    vi_direct_any = defaultdict(list)  # word -> list of vi glosses
    en_to_vi = defaultdict(list)  # (en_word_lower, pos) -> list of vi glosses
    en_to_vi_any = defaultdict(list)  # en_word_lower -> list of vi glosses

    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            try:
                obj = json.loads(line)
            except Exception:
                continue
            lc = obj.get("lang_code")
            if lc not in ("de", "en"):
                continue
            word = (obj.get("word") or "").strip()
            if not word:
                continue
            pos = POS_MAP.get(obj.get("pos") or "other", "other")
            for s in obj.get("senses") or []:
                for g in (s.get("glosses") or [])[:1]:
                    g = g.strip()
                    if not g or g.startswith("Dạng biến tố") or g.startswith("Dạng ") or g.startswith("Số nhiều của") or g.startswith("Thì quá khứ"):
                        continue
                    cg = clean_gloss(g.split("\n")[0])
                    if not cg:
                        continue
                    if lc == "de":
                        if cg not in vi_direct[(word, pos)] and len(vi_direct[(word, pos)]) < 3:
                            vi_direct[(word, pos)].append(cg)
                        if cg not in vi_direct_any[word] and len(vi_direct_any[word]) < 3:
                            vi_direct_any[word].append(cg)
                    else:
                        wl = word.lower()
                        if cg not in en_to_vi[(wl, pos)] and len(en_to_vi[(wl, pos)]) < 2:
                            en_to_vi[(wl, pos)].append(cg)
                        if cg not in en_to_vi_any[wl] and len(en_to_vi_any[wl]) < 2:
                            en_to_vi_any[wl].append(cg)

    print(f"   Direct DE->VI: {len(vi_direct_any)} words; EN->VI bridge: {len(en_to_vi_any)} words.", flush=True)
    return vi_direct, vi_direct_any, en_to_vi, en_to_vi_any


def parse_en_pivot():
    print("[3/6] Streaming kaikki.org-dictionary-English.jsonl.gz (DE->VI pivot)...", flush=True)
    path = CACHE / "kaikki.org-dictionary-English.jsonl.gz"
    # (de_word, pos) -> Counter of vi_word
    pivot_counts = defaultdict(Counter)
    pivot_any = defaultdict(Counter)

    n = 0
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            n += 1
            if n % 250000 == 0:
                print(f"   ... {n} EN entries", flush=True)
            if '"Vietnamese"' not in line or '"German"' not in line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            trs = obj.get("translations") or []
            if not trs:
                continue
            pos = POS_MAP.get(obj.get("pos") or "other", "other")
            by_sense_de = defaultdict(list)
            by_sense_vi = defaultdict(list)
            for t in trs:
                code = t.get("lang_code") or t.get("code")
                w = (t.get("word") or "").strip()
                if not w or len(w) > 50:
                    continue
                sense = t.get("sense") or ""
                if code == "de":
                    # Skip regional/archaic tags if possible
                    tags = set(t.get("tags") or [])
                    if tags & {"Alemannic-German", "Low-German", "archaic", "obsolete"}:
                        continue
                    by_sense_de[sense].append(w)
                elif code == "vi":
                    tags = set(t.get("tags") or [])
                    if tags & {"archaic", "obsolete"}:
                        continue
                    by_sense_vi[sense].append(w)

            for sense, de_words in by_sense_de.items():
                vi_words = by_sense_vi.get(sense)
                if not vi_words:
                    continue
                # Limit to top 3 vi words per sense to reduce noise
                vi_top = vi_words[:3]
                for dw in de_words[:5]:
                    for vw in vi_top:
                        pivot_counts[(dw, pos)][vw] += 1
                        pivot_any[dw][vw] += 1

    print(f"   Pivot VI glosses for {len(pivot_any)} German words.", flush=True)
    return pivot_counts, pivot_any


def load_frequencies(lemmas, forms_map):
    print("[4/6] Mapping frequencies to lemmas...", flush=True)
    surf_freq = Counter()
    for fname in ("de_full.txt", "de_50k.txt"):
        p = CACHE / fname
        if not p.exists():
            continue
        with open(p, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) >= 2 and parts[1].isdigit():
                    w, c = parts[0], int(parts[1])
                    if c > surf_freq[w]:
                        surf_freq[w] = c

    # Build lowercase lookup for forms_map (since de_full.txt is lowercase!)
    lower_to_keys = defaultdict(set)
    for fword, targets in forms_map.items():
        fl = fword.lower()
        for lem, pos, _ in targets:
            if (lem, pos) in lemmas:
                lower_to_keys[fl].add((lem, pos))

    lemma_freq = Counter()
    for w, c in surf_freq.items():
        targets = lower_to_keys.get(w.lower())
        if not targets:
            continue
        # Distribute frequency (prefer exact match or split evenly)
        share = max(1, c // len(targets))
        for k in targets:
            lemma_freq[k] += share

    ranked = lemma_freq.most_common()
    for idx, (k, _) in enumerate(ranked, start=1):
        lemmas[k]["rank"] = idx
        if idx <= 1000:
            lvl = "A1"
        elif idx <= 2000:
            lvl = "A2"
        elif idx <= 4000:
            lvl = "B1"
        elif idx <= 8000:
            lvl = "B2"
        elif idx <= 16000:
            lvl = "C1"
        else:
            lvl = "C2"
        lemmas[k]["level"] = lvl

    print(f"   Ranked {len(ranked)} lemmas.", flush=True)


def load_manual_vi():
    manual = {}
    if MANUAL_DIR.exists():
        for p in sorted(MANUAL_DIR.glob("*.tsv")):
            with open(p, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    parts = line.split("\t")
                    if len(parts) >= 3:
                        lem, pos, vi_str = parts[0].strip(), parts[1].strip(), parts[2].strip()
                        glosses = [g.strip() for g in vi_str.split(";") if g.strip()]
                        if glosses:
                            manual[(lem, pos)] = glosses
    return manual


def article_prefix(gender):
    return {"m": "der ■ ", "f": "die ● ", "n": "das ▲ ", "pl": "die (Pl.) "}.get(gender, "")


def article_short(gender):
    return {"m": "der ", "f": "die ", "n": "das ", "pl": "die (Pl.) "}.get(gender, "")


def format_display(entry, form=None, tag_str=""):
    lem = entry["lemma"]
    pos = entry["pos"]
    head = lem
    if pos == "noun":
        head = f"{article_short(entry['gender'])}{lem}"
        if entry["plural"]:
            head += f", Pl. {entry['plural']}"
    elif pos == "verb":
        v = entry["verb"] or {}
        parts = [p for p in (v.get("praet"), v.get("partizip2")) if p]
        if parts:
            head += f" ({', '.join(parts)})"
    elif pos == "prep" and entry["prep_case"]:
        head += f" (+{entry['prep_case']})"

    prefix = ""
    if form and form != lem:
        tpart = f" ({tag_str})" if tag_str else ""
        prefix = f"{form} → {head}{tpart}"
    else:
        prefix = head

    vi = ", ".join(entry["vi"][:2])
    en = ", ".join(entry["en"][:2])
    if vi and en:
        meaning = f"{vi} · {en}"
    elif vi:
        meaning = vi
    else:
        meaning = en

    disp = f"{prefix} — {meaning}" if meaning else prefix
    if len(disp) > 120:
        disp = disp[:117].rstrip(" ,;·—") + "…"
    return disp


def stardict_sort_key(s: str):
    b = s.encode("utf-8")
    # StarDict stardict_strcmp: ascii lowercase first, then raw bytes
    lower = bytes(c + 32 if 65 <= c <= 90 else c for c in b)
    return (lower, b)


def format_stardict_html(entries_for_word):
    blocks = []
    for e in entries_for_word:
        lem = html.escape(e["lemma"])
        pos = e["pos"]
        lvl = e["level"]
        parts = []

        if pos == "noun":
            art = article_prefix(e["gender"])
            line1 = f"<b>{html.escape(art)}{lem}</b>"
            meta = []
            if e["genitive"]:
                meta.append(f"Gen: {html.escape(e['genitive'])}")
            if e["plural"]:
                meta.append(f"Pl: {html.escape(e['plural'])}")
            if meta:
                line1 += f" <i>({', '.join(meta)})</i>"
        else:
            line1 = f"<b>{lem}</b> <i>[{pos}]</i>"

        line1 += f" <small>[{lvl}]</small>"
        parts.append(line1)

        if pos == "verb" and e["verb"]:
            v = e["verb"]
            vp = []
            if v.get("praes3"): vp.append(f"er/sie {v['praes3']}")
            if v.get("praet"): vp.append(v["praet"])
            if v.get("partizip2"):
                aux = v.get("aux") or "haben"
                vp.append(f"{'ist' if aux == 'sein' else 'hat'} {v['partizip2']}")
            if vp:
                parts.append(f"<small>{html.escape(' · '.join(vp))}</small>")
            hints = []
            if v.get("separable") and v.get("prefix"):
                pref = v["prefix"]
                rest = e["lemma"][len(pref):]
                hints.append(f"động từ tách được: {pref}|{rest}")
            if v.get("reflexive"):
                hints.append("phản thân (sich)")
            if v.get("irregular"):
                hints.append("bất quy tắc")
            if hints:
                parts.append(f"<i><small>💡 {html.escape('; '.join(hints))}</small></i>")

        if pos == "prep" and e["prep_case"]:
            c = e["prep_case"]
            c_note = {
                "Akk": "đi với Akkusativ (cách 4)",
                "Dat": "đi với Dativ (cách 3)",
                "Gen": "đi với Genitiv (cách 2)",
                "Akk/Dat": "Wechselpräposition: Wohin? +Akk / Wo? +Dat",
                "Dat/Gen": "đi với Genitiv (hoặc Dativ trong văn nói)",
            }.get(c, c)
            parts.append(f"<i><small>📌 +{html.escape(c)} ({html.escape(c_note)})</small></i>")

        if e["vi"]:
            parts.append(f"<b>VI:</b> {html.escape('; '.join(e['vi']))}")
        if e["en"]:
            parts.append(f"<small>EN: {html.escape('; '.join(e['en']))}</small>")

        blocks.append("<br/>".join(parts))
    return "<br/><hr/>".join(blocks)


def build_stardict(lemmas, forms_map):
    print("[6/6] Building StarDict 'Deutsch-Việt Lernwörterbuch'...", flush=True)
    DICT_OUT.mkdir(parents=True, exist_ok=True)
    base_name = "Deutsch-Viet-Lernwoerterbuch"

    # Group lemmas by headword string (keep entries that have at least vi or en gloss)
    by_word = defaultdict(list)
    for (lem, pos), e in lemmas.items():
        if e["vi"] or e["en"]:
            by_word[lem].append(e)

    # Sort entries within each word by rank
    for w in by_word:
        by_word[w].sort(key=lambda x: x["rank"] if x["rank"] is not None else 9999999)

    sorted_words = sorted(by_word.keys(), key=stardict_sort_key)
    word_to_idx = {w: i for i, w in enumerate(sorted_words)}

    dict_path = DICT_OUT / f"{base_name}.dict"
    idx_path = DICT_OUT / f"{base_name}.idx"
    syn_path = DICT_OUT / f"{base_name}.syn"
    ifo_path = DICT_OUT / f"{base_name}.ifo"

    # Remove old .dict.dz if present
    dz_path = DICT_OUT / f"{base_name}.dict.dz"
    if dz_path.exists():
        dz_path.unlink()

    offset = 0
    with open(dict_path, "wb") as fdict, open(idx_path, "wb") as fidx:
        for w in sorted_words:
            html_def = format_stardict_html(by_word[w]).encode("utf-8")
            fdict.write(html_def)
            wb = w.encode("utf-8")
            fidx.write(wb + b"\x00" + struct.pack(">II", offset, len(html_def)))
            offset += len(html_def)

    # Build synonyms (.syn) for all inflected forms + lowercase variants
    syn_pairs = set()
    for fword, targets in forms_map.items():
        # Pick best-ranked target lemma that exists in word_to_idx
        best_lem = None
        best_rank = 9999999
        for lem, pos, _ in targets:
            if lem in word_to_idx:
                e = lemmas.get((lem, pos))
                r = e["rank"] if (e and e["rank"] is not None) else 9999998
                if r < best_rank:
                    best_rank = r
                    best_lem = lem
        if best_lem and fword != best_lem:
            syn_pairs.add((fword, word_to_idx[best_lem]))

    sorted_syns = sorted(syn_pairs, key=lambda x: (stardict_sort_key(x[0]), x[1]))
    with open(syn_path, "wb") as fsyn:
        for sw, widx in sorted_syns:
            fsyn.write(sw.encode("utf-8") + b"\x00" + struct.pack(">I", widx))

    # Compress with dictzip
    subprocess.run(["dictzip", str(dict_path)], check=True)

    idx_size = idx_path.stat().st_size
    ifo_content = (
        "StarDict's dict ifo file\n"
        "version=2.4.2\n"
        f"wordcount={len(sorted_words)}\n"
        f"synwordcount={len(sorted_syns)}\n"
        f"idxfilesize={idx_size}\n"
        "bookname=Deutsch-Việt Lernwörterbuch (A1–C2)\n"
        "description=Từ điển học tiếng Đức cho người Việt: giống der/die/das, số nhiều, 3 dạng động từ, giới từ + cách, nghĩa Việt-Anh và tra từ biến thể.\n"
        "sametypesequence=h\n"
    )
    ifo_path.write_text(ifo_content, encoding="utf-8")
    print(f"   StarDict built: {len(sorted_words)} headwords, {len(sorted_syns)} inflected synonyms.", flush=True)

    # Quick self-test
    verify_stardict(DICT_OUT, base_name, ["gehen", "ging", "Haus", "Häuser", "ankommen", "trotz", "schön"])


def verify_stardict(folder: Path, base: str, test_words):
    idx_data = (folder / f"{base}.idx").read_bytes()
    entries = []
    i = 0
    n = len(idx_data)
    while i < n:
        z = idx_data.index(b"\x00", i)
        w = idx_data[i:z].decode("utf-8")
        off, sz = struct.unpack(">II", idx_data[z + 1:z + 9])
        entries.append((w, off, sz))
        i = z + 9
    by_w = {w: (off, sz) for w, off, sz in entries}

    syn_data = (folder / f"{base}.syn").read_bytes()
    syns = {}
    i = 0
    n = len(syn_data)
    while i < n:
        z = syn_data.index(b"\x00", i)
        sw = syn_data[i:z].decode("utf-8")
        widx = struct.unpack(">I", syn_data[z + 1:z + 5])[0]
        syns.setdefault(sw, entries[widx])
        i = z + 5

    raw_dict = gzip.open(folder / f"{base}.dict.dz", "rb").read()
    print("   --- StarDict self-test ---")
    for tw in test_words:
        hit = by_w.get(tw)
        via = "headword"
        if not hit and tw in syns:
            hw, off, sz = syns[tw]
            hit = (off, sz)
            via = f"syn→{hw}"
        if hit:
            off, sz = hit
            txt = raw_dict[off:off + sz].decode("utf-8")
            print(f"   [{tw}] ({via}): {txt[:140]}")
        else:
            print(f"   [{tw}]: NOT FOUND!")


def bridge_en_to_vi(en_glosses, pos, en_to_vi, en_to_vi_any):
    out = []
    for g in en_glosses:
        # Split comma/semicolon synonyms in English gloss e.g. "to go, to walk"
        for part in re.split(r"[,;]", g):
            cand = part.strip().lower()
            cand = re.sub(r"^to\s+", "", cand)
            cand = re.sub(r"^(a|an|the)\s+", "", cand)
            cand = re.sub(r"\([^)]*\)", "", cand).strip()
            if not cand or len(cand) > 35:
                continue
            hits = en_to_vi.get((cand, pos)) or en_to_vi_any.get(cand)
            if hits:
                for h in hits:
                    if h not in out:
                        out.append(h)
                        if len(out) >= 2:
                            return out
    return out


def main():
    LEX_DIR.mkdir(parents=True, exist_ok=True)
    lemmas, forms_map = parse_german_wiktionary()
    vi_direct, vi_direct_any, en_to_vi, en_to_vi_any = parse_vi_wiktionary()
    pivot_counts, pivot_any = parse_en_pivot()
    load_frequencies(lemmas, forms_map)
    manual_vi = load_manual_vi()

    print("[5/6] Merging VI glosses and writing lexicon files...", flush=True)
    stats = Counter()
    top6000_stats = Counter()

    for (lem, pos), e in lemmas.items():
        if (lem, pos) in manual_vi:
            e["vi"] = manual_vi[(lem, pos)]
            e["vi_src"] = "manual"
        elif (lem, pos) in vi_direct:
            e["vi"] = vi_direct[(lem, pos)]
            e["vi_src"] = "wiktionary"
        elif lem in vi_direct_any:
            e["vi"] = vi_direct_any[lem]
            e["vi_src"] = "wiktionary"
        elif (lem, pos) in pivot_counts:
            e["vi"] = [w for w, _ in pivot_counts[(lem, pos)].most_common(3)]
            e["vi_src"] = "pivot"
        elif lem in pivot_any:
            e["vi"] = [w for w, _ in pivot_any[lem].most_common(3)]
            e["vi_src"] = "pivot"
        else:
            bridged = bridge_en_to_vi(e["en"], pos, en_to_vi, en_to_vi_any)
            if bridged:
                e["vi"] = bridged
                e["vi_src"] = "pivot"
            else:
                e["vi"] = []
                e["vi_src"] = None

        src = e["vi_src"] or "none"
        stats[src] += 1
        if e["rank"] is not None and e["rank"] <= 6000:
            top6000_stats[src] += 1

    # Write lexicon.jsonl sorted by rank
    sorted_entries = sorted(
        lemmas.values(),
        key=lambda x: (x["rank"] if x["rank"] is not None else 9999999, x["lemma"], x["pos"])
    )
    with open(LEX_DIR / "lexicon.jsonl", "w", encoding="utf-8") as f:
        for e in sorted_entries:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")

    # Write forms.tsv
    with open(LEX_DIR / "forms.tsv", "w", encoding="utf-8") as f:
        for fword in sorted(forms_map.keys()):
            for lem, pos, tstr in sorted(forms_map[fword]):
                if (lem, pos) in lemmas:
                    f.write(f"{fword}\t{lem}\t{pos}\t{tstr}\n")

    # Write gloss_compact.tsv (sorted by UTF-8 byte order of form, rank <= 20000)
    compact_best = {}  # form -> (rank, lemma, display)
    for fword, targets in forms_map.items():
        if not fword or "\t" in fword or " " in fword:
            continue
        best = None
        for lem, pos, tstr in targets:
            e = lemmas.get((lem, pos))
            if not e or e["rank"] is None or e["rank"] > 20000:
                continue
            if not (e["vi"] or e["en"]):
                continue
            cand = (e["rank"], lem, format_display(e, fword, tstr))
            if best is None or cand[0] < best[0]:
                best = cand
        if best is not None:
            compact_best[fword] = best

    sorted_compact = sorted(compact_best.items(), key=lambda kv: kv[0].encode("utf-8"))
    with open(LEX_DIR / "gloss_compact.tsv", "w", encoding="utf-8") as f:
        for fword, (rank, lem, disp) in sorted_compact:
            f.write(f"{fword}\t{lem}\t{rank}\t{disp}\n")

    print(f"   All lemmas VI coverage: {dict(stats)}", flush=True)
    print(f"   Top 6000 VI coverage:   {dict(top6000_stats)}", flush=True)
    print(f"   gloss_compact.tsv:      {len(sorted_compact)} forms", flush=True)

    build_stardict(lemmas, forms_map)
    print("DONE!", flush=True)


if __name__ == "__main__":
    main()
