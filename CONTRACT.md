# Kindle-Deutsch — shared build contract

Goal: turn a jailbroken **Kindle 10th gen (2019, 6" 600×800 px, 167 ppi, 512 MB RAM, 16-level grayscale, WiFi)**
running **KOReader** into the best possible German-learning device for a Vietnamese learner
(currently mid-A2, target B2; wants explanations in **Vietnamese + English**; Ubuntu computer;
wants the Kindle to fetch daily news itself over WiFi).

All work lives under `/home/antigravity/kindle-deutsch/`.

```
kindle-deutsch/
  CONTRACT.md            <- this file (do not break the formats below)
  build/                 <- build scripts run on Ubuntu/VM (python), one sub-folder per component
  data/lexicon/          <- shared lexicon (produced by the LEXICON component)
  data/cache/            <- big downloads (kaikki, gutenberg ...) – not shipped
  dist/kindle/           <- EXACT mirror of the Kindle USB root (/mnt/us). Everything shipped goes here.
     koreader/data/dict/<DictName>/{*.ifo,*.idx,*.dict.dz,*.syn}
     koreader/plugins/deutschlernen.koplugin/     (custom plugin: annotated daily newspaper)
     koreader/plugins/assistant.koplugin/         (AI tutor plugin, preconfigured)
     koreader/news/feed_config.lua                (built-in News downloader feeds)
     koreader/screensaver-deutsch/*.png           (600x800 grayscale learning cards)
     documents/Deutsch/1_Bücher/*.epub            (annotated classics)
     documents/Deutsch/2_Grammatik/*.epub         (grammar guide in Vietnamese)
     documents/Deutsch/3_Zeitung/                 (plugin writes daily newspaper here)
  docs/                  <- user documentation (Vietnamese)
  install.sh             <- Ubuntu: copy dist/kindle/* onto mounted Kindle
```

## Language & style rules
* Explanations: **Vietnamese first, English second** (e.g. `đi · to go`). Grammar terms: German term + Vietnamese
  (e.g. `Präteritum (quá khứ đơn)`).
* Noun gender always shown with article: `der Tisch, -e` / `die Hand, ¨-e` / `das Kind, -er`.
  On e-ink (grayscale) mark gender with article text + optional symbol: der ■ / die ● / das ▲ (no colour).
* Target device is e-ink: no colours, high contrast, avoid tiny fonts, keep HTML/CSS simple (crengine).

## Lexicon formats (data/lexicon/) — produced by LEXICON component
1. `lexicon.jsonl` — one JSON object per line, keyed by (lemma,pos):
```json
{"lemma":"gehen","pos":"verb","gender":null,"plural":null,"genitive":null,
 "verb":{"praes3":"geht","praet":"ging","partizip2":"gegangen","aux":"sein","separable":false,"prefix":null,
         "reflexive":false,"irregular":true},
 "prep_case":null,
 "en":["to go","to walk"],"vi":["đi","đi bộ"],"vi_src":"manual|wiktionary|pivot|mt",
 "rank":45,"level":"A1"}
```
   * `pos` ∈ noun, verb, adj, adv, prep, conj, pron, det, num, intj, part, other
   * `gender` ∈ "m","f","n","pl" or null; `plural` e.g. "Hände"; `genitive` e.g. "Hand"
   * `prep_case` ∈ "Akk","Dat","Gen","Akk/Dat","Dat/Gen" or null
   * `rank` = frequency rank of the lemma (1 = most frequent) or null
   * `level` from rank: ≤1000 A1, ≤2000 A2, ≤4000 B1, ≤8000 B2, ≤16000 C1, else C2 (null rank → C2)
2. `forms.tsv` — `form<TAB>lemma<TAB>pos<TAB>tags` (case-sensitive form; tags free text in German grammar terms,
   e.g. `Präteritum 1/3sg`, `Partizip II`, `Dativ Plural`). Includes the lemma itself.
3. `gloss_compact.tsv` — for on-device use (plugin). One line per surface form, UTF-8:
   `form<TAB>lemma<TAB>rank<TAB>display` where `display` is short plain text, e.g.
   `die Hand, ¨-e — bàn tay · hand` or `ging → gehen (Präteritum) — đi · to go`. Keep each display ≤ 120 chars.
   Sorted by form (byte order). Only lemmas with rank ≤ 30000 (keep file < ~15 MB).

## Cross-component conventions
* Annotation threshold default for this learner: annotate lemmas with `rank > 1500` (configurable).
* Footnotes in EPUB/HTML must work as KOReader popups: use
  `<a epub:type="noteref" href="#n12" id="r12">Wort</a>` … `<aside epub:type="footnote" id="n12">…</aside>`
  (EPUB3) — or for plain HTML `<a href="#n12" class="noteref">` with target `<div class="footnote" id="n12">`.
* Python deps: install with `pip install --user ...`; keep `build/<component>/requirements.txt`.
* Never commit huge caches into dist/. dist/kindle total should stay well under 1 GB.
