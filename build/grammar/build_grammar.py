#!/usr/bin/env python3
"""
Build 3 Vietnamese-language German grammar & study-plan EPUB3 books for Kindle/KOReader
plus data/grammar_cards.json for 600x800 e-ink screensaver flashcards.
"""
import html
import json
import subprocess
import uuid
import zipfile
from pathlib import Path

ROOT = Path("/home/antigravity/kindle-deutsch")
OUT_DIR = ROOT / "dist/kindle/documents/Deutsch/2_Grammatik"
CARDS_JSON = ROOT / "data/grammar_cards.json"
EPUBCHECK = ROOT / "data/cache/epubcheck-5.1.0/epubcheck.jar"

CSS = """
body { font-family: Georgia, serif; line-height: 1.5; margin: 0.7em; }
h1 { font-size: 1.35em; border-bottom: 2px solid #000; padding-bottom: 0.25em; }
h2 { font-size: 1.15em; margin-top: 1.1em; border-left: 3px solid #000; padding-left: 0.4em; }
h3 { font-size: 1.02em; margin-top: 0.8em; }
table { width: 100%; border-collapse: collapse; margin: 0.7em 0; font-size: 0.88em; }
th, td { border: 1px solid #000; padding: 0.3em 0.4em; text-align: left; vertical-align: top; }
th { background: #e8e8e8; font-weight: bold; }
.box { border: 1px solid #000; padding: 0.55em 0.7em; margin: 0.8em 0; }
.tip { border-left: 4px solid #000; padding: 0.4em 0.7em; margin: 0.7em 0; font-style: italic; }
.ex { margin: 0.35em 0 0.35em 0.6em; }
.de { font-weight: bold; }
a.noteref { text-decoration: none; border-bottom: 1px dotted #000; font-weight: bold; color: inherit; }
.footnotes { margin-top: 1.4em; border-top: 1px dashed #666; padding-top: 0.5em; font-size: 0.85em; }
aside { margin-bottom: 0.35em; }
"""


def make_epub(out_path: Path, title: str, subtitle: str, lang: str, chapters: list):
    """
    chapters: list of dicts {id, title, html_body, footnotes: [(id, text), ...]}
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    uid = f"kindle-deutsch-{out_path.stem}"

    with zipfile.ZipFile(out_path, "w") as zf:
        zf.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        zf.writestr("META-INF/container.xml", """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>""", compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/style.css", CSS, compress_type=zipfile.ZIP_DEFLATED)

        # Cover
        cover = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="{lang}" lang="{lang}">
<head><meta charset="UTF-8"/><title>{html.escape(title)}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
<h1>{html.escape(title)}</h1>
<p><i>{html.escape(subtitle)}</i></p>
<div class="box">
<p><b>Ký hiệu dùng trong sách (tối ưu màn hình e-ink đen trắng):</b></p>
<ul>
<li><b>der ■</b> = giống đực (Maskulinum)</li>
<li><b>die ●</b> = giống cái (Femininum)</li>
<li><b>das ▲</b> = giống trung (Neutrum)</li>
<li>Chạm vào chữ <u><b>[Xem đáp án]</b></u> trong các bài tập nhỏ để mở popup đáp án ngay trong KOReader.</li>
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

        for idx, ch in enumerate(chapters, start=1):
            fname = f"ch_{idx:02d}.xhtml"
            cid = f"ch_{idx:02d}"
            fn_html = ""
            if ch.get("footnotes"):
                asides = "\n".join(
                    f'<aside epub:type="footnote" id="{fid}"><p>{ftxt}</p></aside>'
                    for fid, ftxt in ch["footnotes"]
                )
                fn_html = f'<section class="footnotes"><h3>Đáp án &amp; Ghi chú</h3>{asides}</section>'

            xhtml = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="{lang}" lang="{lang}">
<head><meta charset="UTF-8"/><title>{html.escape(ch['title'])}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
<h1>{html.escape(ch['title'])}</h1>
{ch['body']}
{fn_html}
</body>
</html>"""
            zf.writestr(f"OEBPS/{fname}", xhtml, compress_type=zipfile.ZIP_DEFLATED)
            manifest.append(f'<item id="{cid}" href="{fname}" media-type="application/xhtml+xml"/>')
            spine.append(f'<itemref idref="{cid}"/>')
            nav_items.append(f'<li><a href="{fname}">{html.escape(ch["title"])}</a></li>')

        nav_xhtml = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="{lang}" lang="{lang}">
<head><meta charset="UTF-8"/><title>Mục lục</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
<nav epub:type="toc" id="toc">
<h1>Mục lục</h1>
<ol>
{''.join(nav_items)}
</ol>
</nav>
</body>
</html>"""
        zf.writestr("OEBPS/nav.xhtml", nav_xhtml, compress_type=zipfile.ZIP_DEFLATED)

        opf = f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.godot.org/opf" version="3.0" unique-identifier="uid">""".replace("http://www.godot.org/opf", "http://www.idpf.org/2007/opf") + f"""
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="uid">{uid}</dc:identifier>
    <dc:title>{html.escape(title)}</dc:title>
    <dc:language>{lang}</dc:language>
    <dc:creator>Kindle-Deutsch</dc:creator>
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


def book1_chapters():
    return [
        {
            "title": "Chương 1: Mạo từ & Quy tắc đoán giống (Artikel & Genus)",
            "body": """
<p>Mọi danh từ tiếng Đức đều viết hoa và có một trong ba giống: <b>der ■</b> (đực), <b>die ●</b> (cái), <b>das ▲</b> (trung). Số nhiều luôn dùng <b>die</b>. Khi học từ mới, hãy luôn học kèm mạo từ và số nhiều (ví dụ: <span lang="de"><b>der ■ Tisch, -e</b></span>).</p>
<h2>1. Quy tắc đoán giống theo hậu tố (rất chính xác)</h2>
<table>
<tr><th>Giống</th><th>Hậu tố / Nhóm nghĩa</th><th>Ví dụ</th></tr>
<tr><td><b>der ■</b></td><td>-er (người/máy), -ling, -ig, -ich, -ismus, -or; ngày, tháng, mùa, hướng</td><td><span lang="de">der Lehrer, der Frühling, der Montag, der Motor</span></td></tr>
<tr><td><b>die ●</b></td><td><b>-ung, -heit, -keit, -schaft, -tion, -tät, -ik, -ei, -in</b>; đa số danh từ tận cùng -e</td><td><span lang="de">die Zeitung, die Freiheit, die Freundschaft, die Musik</span></td></tr>
<tr><td><b>das ▲</b></td><td><b>-chen, -lein</b> (nhỏ bé), <b>-ment, -um, -tum, -ma</b>; động từ/tính từ danh từ hóa; tiền tố <b>Ge-</b></td><td><span lang="de">das Mädchen, das Studium, das Lesen, das Gebäude</span></td></tr>
</table>
<div class="tip"><b>Lỗi người Việt hay gặp:</b> <span lang="de">das Mädchen</span> (cô gái) là giống trung ▲ vì có đuôi <b>-chen</b>, KHÔNG phải die! Tương tự: <span lang="de">das Problem, das Thema, das Auto</span> đều là <b>das ▲</b>.</div>
<h2>2. Bài tập nhanh</h2>
<p>Chọn mạo từ đúng (der/die/das): 1) ___ Gesundheit · 2) ___ Büchlein · 3) ___ Optimismus · 4) ___ Entwicklung. <a epub:type="noteref" class="noteref" href="#b1_c1_a1">[Xem đáp án]</a></p>
""",
            "footnotes": [
                ("b1_c1_a1", "1) <b>die ● Gesundheit</b> (-heit) · 2) <b>das ▲ Büchlein</b> (-lein) · 3) <b>der ■ Optimismus</b> (-ismus) · 4) <b>die ● Entwicklung</b> (-ung).")
            ],
        },
        {
            "title": "Chương 2: 4 Cách trong tiếng Đức (Kasus: Nom, Akk, Dat, Gen)",
            "body": """
<p>Tiếng Đức dùng 4 cách (Kasus) để xác định vai trò ngữ pháp của danh từ trong câu — thay vì chỉ dựa vào trật tự từ như tiếng Việt hay tiếng Anh:</p>
<ul>
<li><b>Nominativ (Cách 1 — Chủ ngữ):</b> Ai / Cái gì? (<span lang="de">Wer? Was?</span>)</li>
<li><b>Akkusativ (Cách 4 — Tân ngữ trực tiếp):</b> Ai / Cái gì chịu tác động? (<span lang="de">Wen? Was?</span>)</li>
<li><b>Dativ (Cách 3 — Tân ngữ gián tiếp):</b> Cho ai? (<span lang="de">Wem?</span>)</li>
<li><b>Genitiv (Cách 2 — Sở hữu):</b> Của ai? (<span lang="de">Wessen?</span>) — rất hay gặp trong báo chí &amp; tiểu thuyết.</li>
</ul>
<h2>Bảng biến cách mạo từ xác định &amp; bất định</h2>
<table>
<tr><th>Cách</th><th>der ■</th><th>die ●</th><th>das ▲</th><th>Plural</th></tr>
<tr><td><b>Nom</b></td><td>der / ein</td><td>die / eine</td><td>das / ein</td><td>die / —</td></tr>
<tr><td><b>Akk</b></td><td><b>den / einen</b></td><td>die / eine</td><td>das / ein</td><td>die / —</td></tr>
<tr><td><b>Dat</b></td><td><b>dem / einem</b></td><td><b>der / einer</b></td><td><b>dem / einem</b></td><td><b>den (+n)</b></td></tr>
<tr><td><b>Gen</b></td><td><b>des (+s/es)</b></td><td><b>der</b></td><td><b>des (+s/es)</b></td><td><b>der</b></td></tr>
</table>
<div class="ex"><span lang="de" class="de">Der Mann (Nom) gibt dem Kind (Dat) einen Apfel (Akk).</span><br/>Người đàn ông đưa cho đứa trẻ một quả táo.</div>
<div class="ex"><span lang="de" class="de">Das Haus des Lehrers (Gen) ist groß.</span><br/>Ngôi nhà của thầy giáo thì lớn.</div>
<div class="tip"><b>Mẹo nhớ nhanh:</b> Ở Akkusativ, CHỈ giống đực đổi (der → den, ein → einen). Ở Dativ số nhiều, danh từ thêm <b>-n</b> (<span lang="de">mit den Kinder<b>n</b></span>).</div>
<p><b>Bài tập:</b> Điền mạo từ đúng: Ich helfe ___ (der) Freund. · Er liest ___ (der) Brief. <a epub:type="noteref" class="noteref" href="#b1_c2_a1">[Xem đáp án]</a></p>
""",
            "footnotes": [
                ("b1_c2_a1", "Ich helfe <b>dem</b> Freund (helfen + Dat). · Er liest <b>den</b> Brief (lesen + Akk, der Brief → den Brief).")
            ],
        },
        {
            "title": "Chương 3: Giới từ (Präpositionen: Akk, Dat, Wechsel, Gen)",
            "body": """
<p>Giới từ quyết định cách của danh từ đứng sau nó. Đây là một trong những điểm quan trọng nhất ở trình độ A2 → B1.</p>
<table>
<tr><th>Nhóm</th><th>Giới từ</th><th>Cách nhớ &amp; Ví dụ</th></tr>
<tr><td><b>+ Akkusativ</b></td><td><span lang="de">bis, durch, für, gegen, ohne, um</span></td><td><i>"FUDGO + bis"</i>: <span lang="de">für <b>den</b> Kurs, ohne <b>mich</b></span></td></tr>
<tr><td><b>+ Dativ</b></td><td><span lang="de">aus, außer, bei, mit, nach, seit, von, zu, gegenüber</span></td><td><i>"Aus-bei-mit-nach-seit-von-zu"</i>: <span lang="de">mit <b>dem</b> Zug, zur (=zu der) Schule</span></td></tr>
<tr><td><b>Wechsel (Akk/Dat)</b></td><td><span lang="de">an, auf, hinter, in, neben, über, unter, vor, zwischen</span></td><td><b>Wohin?</b> (chuyển động tới đâu) → <b>Akk</b><br/><b>Wo?</b> (vị trí tĩnh) → <b>Dat</b></td></tr>
<tr><td><b>+ Genitiv</b></td><td><span lang="de">trotz, während, wegen, statt</span></td><td><span lang="de">trotz <b>des</b> Regens</span> (mặc dù trời mưa)</td></tr>
</table>
<h2>Ví dụ đối chiếu Wechselpräpositionen</h2>
<div class="ex"><span lang="de" class="de">Ich lege das Buch auf <u>den Tisch</u> (Akk — Wohin?).</span> — Tôi đặt cuốn sách lên bàn.</div>
<div class="ex"><span lang="de" class="de">Das Buch liegt auf <u>dem Tisch</u> (Dat — Wo?).</span> — Cuốn sách nằm trên bàn.</div>
<p><b>Bài tập:</b> 1) Wir fahren in ___ (die) Stadt. · 2) Wir wohnen in ___ (die) Stadt. <a epub:type="noteref" class="noteref" href="#b1_c3_a1">[Xem đáp án]</a></p>
""",
            "footnotes": [
                ("b1_c3_a1", "1) in <b>die</b> Stadt (Wohin? → Akk) · 2) in <b>der</b> Stadt (Wo? → Dat).")
            ],
        },
        {
            "title": "Chương 4: Trật tự từ & Vị trí động từ (V2, Satzklammer, Nebensatz)",
            "body": """
<p>Hiểu cấu trúc câu giúp bạn đọc báo và tiểu thuyết tiếng Đức nhanh gấp đôi mà không bị "lạc" khi câu dài.</p>
<h2>1. Quy tắc V2 (Câu trần thuật chính — Hauptsatz)</h2>
<p>Động từ chia ngôi LUÔN đứng ở <b>vị trí số 2</b> (không phải từ số 2, mà là <i>thành phần</i> số 2!). Nếu trạng ngữ thời gian đứng đầu câu, chủ ngữ phải đảo ra sau động từ:</p>
<div class="ex"><span lang="de" class="de">Heute <u>lese</u> ich eine deutsche Zeitung.</span> (Hôm nay tôi đọc một tờ báo Đức.)</div>
<h2>2. Khung câu (Satzklammer)</h2>
<p>Khi có trợ động từ, động từ khuyết thiếu hoặc động từ tách, thành phần thứ 2 (Infinitiv / Partizip II / tiền tố tách) bị đẩy ra <b>tận cuối câu</b>:</p>
<div class="ex"><span lang="de" class="de">Ich <u>möchte</u> heute Abend ein interessantes Buch <u>lesen</u>.</span></div>
<div class="ex"><span lang="de" class="de">Er <u>hat</u> gestern seinen alten Freund <u>getroffen</u>.</span></div>
<h2>3. Mệnh đề phụ (Nebensatz — Động từ chia đứng CUỐI câu)</h2>
<p>Sau các liên từ phụ thuộc (<span lang="de">weil, dass, wenn, als, ob, obwohl, während</span>), động từ chia bị đẩy xuống cuối cùng:</p>
<div class="ex"><span lang="de" class="de">Ich lerne Deutsch, weil ich in Deutschland <u>studieren möchte</u>.</span></div>
<div class="tip"><b>Mẹo đọc nhanh trên Kindle:</b> Khi gặp câu dài bắt đầu bằng <span lang="de">weil/dass/obwohl</span>, hãy liếc nhanh xuống <b>cuối mệnh đề</b> để tìm động từ chính trước!</div>
""",
            "footnotes": [],
        },
        {
            "title": "Chương 5: Động từ tách được, Khuyết thiếu & Phản thân",
            "body": """
<h2>1. Động từ tách được (Trennbare Verben)</h2>
<p>Tiền tố mang trọng âm (<span lang="de">ab-, an-, auf-, aus-, ein-, mit-, nach-, vor-, weg-, zu-, zurück-</span>) tách ra đứng cuối câu ở thì hiện tại và Präteritum:</p>
<div class="ex"><span lang="de" class="de">an|fangen → Der Kurs <u>fängt</u> um 9 Uhr <u>an</u>.</span> (Khóa học bắt đầu lúc 9 giờ.)</div>
<p>Ở Partizip II, <b>-ge-</b> chèn vào giữa: <span lang="de">an<b>ge</b>fangen</span>. Ở <i>zu + Infinitiv</i>: <span lang="de">an<b>zu</b>fangen</span>.</p>
<p><b>Không tách (Untrennbare):</b> <span lang="de">be-, emp-, ent-, er-, ge-, miss-, ver-, zer-</span> (Partizip II KHÔNG có ge-: <span lang="de">verstehen → verstanden</span>).</p>
<h2>2. Động từ khuyết thiếu (Modalverben)</h2>
<table>
<tr><th>Động từ</th><th>Nghĩa Việt · Anh</th><th>ich / er (Präsens)</th><th>Präteritum</th></tr>
<tr><td><b>können</b></td><td>có thể · can</td><td>kann</td><td>konnte</td></tr>
<tr><td><b>müssen</b></td><td>phải · must</td><td>muss</td><td>musste</td></tr>
<tr><td><b>dürfen</b></td><td>được phép · may</td><td>darf</td><td>durfte</td></tr>
<tr><td><b>sollen</b></td><td>nên, được yêu cầu · should</td><td>soll</td><td>sollte</td></tr>
<tr><td><b>wollen</b></td><td>muốn · want</td><td>will</td><td>wollte</td></tr>
<tr><td><b>mögen</b></td><td>thích (möchte: muốn)</td><td>mag</td><td>mochte</td></tr>
</table>
<h2>3. Động từ phản thân (Reflexive Verben)</h2>
<p>Đại từ phản thân <span lang="de">mich/dich/sich/uns/euch/sich</span> (Akk) hoặc <span lang="de">mir/dir/sich</span> (Dat khi đã có tân ngữ Akk khác):</p>
<div class="ex"><span lang="de" class="de">Ich freue <u>mich</u> auf den Urlaub.</span> (Tôi mong chờ kỳ nghỉ.)</div>
<div class="ex"><span lang="de" class="de">Ich merke <u>mir</u> das neue Wort.</span> (Tôi ghi nhớ từ mới này — <i>mir</i> là Dativ vì <i>das Wort</i> đã là Akkusativ.)</div>
""",
            "footnotes": [],
        },
        {
            "title": "Chương 6: Thì quá khứ — Perfekt & Präteritum",
            "body": """
<h2>1. Perfekt (Quá khứ trong văn nói &amp; giao tiếp hằng ngày)</h2>
<p>Cấu tạo: <b>haben / sein</b> (vị trí 2) + ... + <b>Partizip II</b> (cuối câu).</p>
<ul>
<li>Dùng <b>sein</b> với động từ chỉ <i>di chuyển</i> (<span lang="de">gehen, fahren, kommen, fliegen</span>), <i>thay đổi trạng thái</i> (<span lang="de">aufwachen, sterben, werden</span>) và 3 động từ đặc biệt: <span lang="de">sein, bleiben, passieren</span>.</li>
<li>Còn lại dùng <b>haben</b> (bao gồm mọi động từ phản thân và ngoại động từ).</li>
</ul>
<h2>2. Präteritum (Quá khứ đơn — BẮT BUỘC để đọc truyện &amp; báo!)</h2>
<p>Trong tiểu thuyết (Grimm, Storm, Kafka) và báo chí, <b>Präteritum</b> là thì kể chuyện chủ đạo. Với <span lang="de">sein, haben</span> và Modalverben, người Đức dùng Präteritum ngay cả khi nói.</p>
<table>
<tr><th>Infinitiv</th><th>Präteritum</th><th>Partizip II</th><th>Nghĩa</th></tr>
<tr><td>gehen</td><td><b>ging</b></td><td>ist gegangen</td><td>đi</td></tr>
<tr><td>kommen</td><td><b>kam</b></td><td>ist gekommen</td><td>đến</td></tr>
<tr><td>sehen</td><td><b>sah</b></td><td>hat gesehen</td><td>nhìn thấy</td></tr>
<tr><td>sprechen</td><td><b>sprach</b></td><td>hat gesprochen</td><td>nói</td></tr>
<tr><td>nehmen</td><td><b>nahm</b></td><td>hat genommen</td><td>lấy</td></tr>
<tr><td>finden</td><td><b>fand</b></td><td>hat gefunden</td><td>tìm thấy</td></tr>
<tr><td>geben</td><td><b>gab</b></td><td>hat gegeben</td><td>cho, đưa</td></tr>
<tr><td>stehen</td><td><b>stand</b></td><td>hat gestanden</td><td>đứng</td></tr>
</table>
<p><b>Mẹo:</b> Trong bộ tiểu thuyết có chú thích của dự án này, mọi động từ Präteritum bất quy tắc đều được gắn popup nhắc dạng gốc ngay lần đầu xuất hiện trong chương!</p>
""",
            "footnotes": [],
        },
        {
            "title": "Chương 7: Chia đuôi tính từ (Adjektivdeklination) & So sánh",
            "body": """
<p>Tính từ đứng <i>trước</i> danh từ phải chia đuôi. Thay vì học thuộc lòng 48 ô, hãy dùng <b>quy tắc tín hiệu giống (Signal-Regel)</b>:</p>
<div class="box">
<b>Quy tắc 3 bước:</b><br/>
1. Mạo từ trước đó <b>đã chỉ rõ giống &amp; cách</b> (như <i>der, die, das, dem, den, des</i>) → tính từ chỉ cần đuôi yếu <b>-e</b> (ở Nom số ít + Akk giống cái/trung) hoặc <b>-en</b> (mọi ô còn lại!).<br/>
2. Mạo từ <b>chưa chỉ rõ giống</b> (<i>ein, kein, mein</i> ở Nom đực/trung và Akk trung) → tính từ phải gánh đuôi của <i>der/das</i>: <b>-er / -es</b>.<br/>
3. Không có mạo từ (Nullartikel) → tính từ tự mang đuôi của mạo từ xác định (trừ Gen đực/trung dùng <b>-en</b>).
</div>
<table>
<tr><th>Cách</th><th>Sau der/die/das</th><th>Sau ein/mein</th><th>Không mạo từ</th></tr>
<tr><td>Nom (m/f/n/pl)</td><td>-e / -e / -e / -en</td><td><b>-er / -e / -es</b> / -en</td><td>-er / -e / -es / -e</td></tr>
<tr><td>Akk (m/f/n/pl)</td><td>-en / -e / -e / -en</td><td>-en / -e / <b>-es</b> / -en</td><td>-en / -e / -es / -e</td></tr>
<tr><td>Dat (tất cả)</td><td><b>-en</b></td><td><b>-en</b></td><td>-em / -er / -em / -en</td></tr>
<tr><td>Gen (tất cả)</td><td><b>-en</b></td><td><b>-en</b></td><td>-en / -er / -en / -er</td></tr>
</table>
<h2>So sánh hơn &amp; nhất (Komparativ / Superlativ)</h2>
<p>Thêm <b>-er</b> (so sánh hơn) và <b>am ...-sten / der ...-ste</b> (so sánh nhất). Bất quy tắc hay gặp: <span lang="de">gut – besser – am besten; viel – mehr – am meisten; gern – lieber – am liebsten; hoch – höher – am höchsten</span>.</p>
<p><b>Bài tập:</b> Điền đuôi tính từ: ein schön___ Tag · mit einem gut___ Freund · kalt___ Wasser. <a epub:type="noteref" class="noteref" href="#b1_c7_a1">[Xem đáp án]</a></p>
""",
            "footnotes": [
                ("b1_c7_a1", "ein schön<b>er</b> Tag (der Tag, Nom) · mit einem gut<b>en</b> Freund (Dat → luôn -en) · kalt<b>es</b> Wasser (das Wasser, không mạo từ).")
            ],
        },
        {
            "title": "Chương 8: Mệnh đề phụ (Nebensätze), Mệnh đề quan hệ & zu + Infinitiv",
            "body": """
<h2>1. Các liên từ phụ thuộc thiết yếu (động từ chia ra cuối câu)</h2>
<ul>
<li><b>weil / da</b> (bởi vì): <span lang="de">Ich bleibe zu Hause, weil ich krank <u>bin</u>.</span></li>
<li><b>dass</b> (rằng): <span lang="de">Ich weiß, dass Deutsch Übung <u>braucht</u>.</span></li>
<li><b>wenn</b> (nếu / mỗi khi) vs. <b>als</b> (khi — 1 lần trong quá khứ!): <span lang="de">Als ich Kind <u>war</u>, las ich oft Märchen.</span></li>
<li><b>ob</b> (liệu rằng — câu hỏi gián tiếp): <span lang="de">Ich frage mich, ob es morgen <u>regnet</u>.</span></li>
<li><b>obwohl</b> (mặc dù): <span lang="de">Er geht spazieren, obwohl es <u>regnet</u>.</span></li>
</ul>
<h2>2. Mệnh đề quan hệ (Relativsätze)</h2>
<p>Đại từ quan hệ giống hệt mạo từ xác định (<i>der/die/das</i>), trừ <b>Dativ Plural = denen</b> và <b>Genitiv = dessen / deren</b>. Giống &amp; số lấy theo danh từ được bổ nghĩa; cách lấy theo động từ trong mệnh đề phụ.</p>
<div class="ex"><span lang="de" class="de">Das ist das Buch, <u>das</u> ich gestern gekauft habe.</span> (Đó là cuốn sách mà tôi đã mua hôm qua.)</div>
<h2>3. Cấu trúc zu + Infinitiv</h2>
<p>Dùng sau các cụm như <span lang="de">versuchen, hoffen, vergessen, anfangen, es ist wichtig</span>:</p>
<div class="ex"><span lang="de" class="de">Es ist wichtig, jeden Tag 15 Minuten Deutsch <u>zu lesen</u>.</span></div>
""",
            "footnotes": [],
        },
        {
            "title": "Chương 9: Konjunktiv II cơ bản, Mệnh lệnh & Phủ định",
            "body": """
<h2>1. Konjunktiv II (Giả định, ước muốn, nhờ vả lịch sự)</h2>
<p>Dùng <b>würde + Infinitiv</b> cho hầu hết động từ, và dùng dạng trực tiếp cho các động từ cốt lõi:</p>
<ul>
<li><span lang="de">haben → <b>hätte</b></span> · <span lang="de">sein → <b>wäre</b></span> · <span lang="de">können → <b>könnte</b></span> · <span lang="de">müssen → <b>müsste</b></span> · <span lang="de">sollen → <b>sollte</b></span></li>
</ul>
<div class="ex"><span lang="de" class="de">Wenn ich mehr Zeit <u>hätte</u>, <u>würde</u> ich nach Berlin fahren.</span> (Nếu có thêm thời gian, tôi sẽ đi Berlin.)</div>
<h2>2. Phủ định: nicht vs. kein</h2>
<ul>
<li><b>kein</b> phủ định danh từ <i>không có mạo từ</i> hoặc có <i>ein/eine</i>: <span lang="de">Ich habe <b>keine</b> Zeit.</span></li>
<li><b>nicht</b> phủ định động từ, tính từ, trạng từ, hoặc danh từ có mạo từ xác định/sở hữu: <span lang="de">Das ist <b>nicht</b> mein Buch.</span></li>
</ul>
""",
            "footnotes": [],
        },
    ]


def book2_chapters():
    return [
        {
            "title": "Chương 1: Câu bị động (Passiv: Vorgangs- & Zustandspassiv)",
            "body": """
<p>Báo chí Đức (Tagesschau, DW) dùng câu bị động cực kỳ thường xuyên vì muốn nhấn mạnh <i>hành động / kết quả</i> hơn là người thực hiện.</p>
<table>
<tr><th>Loại / Thì</th><th>Cấu trúc</th><th>Ví dụ</th></tr>
<tr><td><b>Vorgangspassiv Präsens</b></td><td>werden + Partizip II</td><td><span lang="de">Das Gesetz <u>wird</u> heute <u>beschlossen</u>.</span></td></tr>
<tr><td><b>Vorgangspassiv Präteritum</b></td><td>wurde + Partizip II</td><td><span lang="de">Die Brücke <u>wurde</u> 1990 <u>gebaut</u>.</span></td></tr>
<tr><td><b>Vorgangspassiv Perfekt</b></td><td>ist + P.II + <b>worden</b></td><td><span lang="de">Der Vertrag <u>ist</u> unterzeichnet <u>worden</u>.</span></td></tr>
<tr><td><b>Passiv mit Modalverb</b></td><td>Modal + P.II + <b>werden</b></td><td><span lang="de">Das Problem <u>muss</u> gelöst <u>werden</u>.</span></td></tr>
<tr><td><b>Zustandspassiv</b> (trạng thái)</td><td>sein + Partizip II</td><td><span lang="de">Das Geschäft <u>ist</u> geschlossen.</span></td></tr>
</table>
<div class="tip"><b>Chú ý:</b> Tác nhân trực tiếp (người/tổ chức) dùng <b>von + Dat</b>; phương tiện/nguyên nhân dùng <b>durch + Akk</b>.</div>
<p><b>Bài tập:</b> Chuyển sang bị động Präteritum: "Man baute ein neues Museum." <a epub:type="noteref" class="noteref" href="#b2_c1_a1">[Xem đáp án]</a></p>
""",
            "footnotes": [
                ("b2_c1_a1", "<b>Ein neues Museum wurde gebaut.</b> (Lược bỏ chủ ngữ chung 'man'.)")
            ],
        },
        {
            "title": "Chương 2: Plusquamperfekt & Konjunktiv II quá khứ",
            "body": """
<h2>1. Plusquamperfekt (Quá khứ hoàn thành)</h2>
<p>Diễn tả hành động xảy ra <b>trước</b> một hành động quá khứ khác (rất hay đi với liên từ <span lang="de">nachdem</span>): <b>hatte / war + Partizip II</b>.</p>
<div class="ex"><span lang="de" class="de">Nachdem er das Buch <u>gelesen hatte</u>, <u>ging</u> er spazieren.</span><br/>Sau khi đã đọc xong cuốn sách, anh ấy đi dạo.</div>
<h2>2. Konjunktiv II der Vergangenheit (Giả định không có thật trong quá khứ)</h2>
<p>Cấu trúc: <b>hätte / wäre + Partizip II</b> (diễn tả điều đã không xảy ra hoặc sự tiếc nuối).</p>
<div class="ex"><span lang="de" class="de">Wenn ich früher <u>losgefahren wäre</u>, <u>hätte</u> ich den Zug nicht <u>verpasst</u>.</span><br/>Giá mà tôi xuất phát sớm hơn thì đã không lỡ tàu.</div>
""",
            "footnotes": [],
        },
        {
            "title": "Chương 3: Konjunktiv I — Bí kíp đọc báo tiếng Đức (Indirekte Rede)",
            "body": """
<p>Nếu bạn mở báo <i>tagesschau.de</i> hay <i>DW</i> và thấy những dạng động từ "lạ" như <span lang="de"><b>er sei, sie habe, es gebe, man müsse, die Regierung wolle</b></span> — đó chính là <b>Konjunktiv I</b>!</p>
<div class="box">
<b>Ý nghĩa:</b> Báo chí Đức dùng Konjunktiv I để <b>trích dẫn gián tiếp lời người khác nói</b> mà giữ thái độ trung lập ("theo lời ông ấy thì..."). Khi dịch sang tiếng Việt, bạn chỉ cần dịch như thì bình thường kèm ý "cho biết / nói rằng".
</div>
<table>
<tr><th>Động từ</th><th>Indikativ (3.Sg)</th><th>Konjunktiv I (3.Sg)</th><th>Ví dụ báo chí</th></tr>
<tr><td>sein</td><td>ist</td><td><b>sei</b></td><td><span lang="de">Die Lage <u>sei</u> stabil.</span></td></tr>
<tr><td>haben</td><td>hat</td><td><b>habe</b></td><td><span lang="de">Er <u>habe</u> keine Zeit.</span></td></tr>
<tr><td>können</td><td>kann</td><td><b>könne</b></td><td><span lang="de">Man <u>könne</u> helfen.</span></td></tr>
<tr><td>müssen</td><td>muss</td><td><b>müsse</b></td><td><span lang="de">Es <u>müsse</u> gehandelt werden.</span></td></tr>
<tr><td>werden</td><td>wird</td><td><b>werde</b></td><td><span lang="de">Der Preis <u>werde</u> steigen.</span></td></tr>
<tr><td>động từ thường</td><td>kommt / sagt</td><td><b>komme / sage</b></td><td><span lang="de">Sie <u>plane</u> eine Reform.</span></td></tr>
</table>
<p><i>Lưu ý:</i> Khi Konjunktiv I trùng với Indikativ (thường ở ngôi số nhiều <i>sie haben</i>), báo chí sẽ mượn <b>Konjunktiv II</b> (<span lang="de">sie hätten, sie würden</span>).</p>
""",
            "footnotes": [],
        },
        {
            "title": "Chương 4: Cụm phân từ (Partizipialattribute) & Nominalstil",
            "body": """
<h2>1. Cụm phân từ mở rộng (Partizip I &amp; II làm định ngữ)</h2>
<p>Đặc sản của báo chí và văn học B2: thay vì viết mệnh đề quan hệ sau danh từ, tiếng Đức nhồi cả cụm vào <b>giữa mạo từ và danh từ</b>!</p>
<ul>
<li><b>Partizip I (Infinitiv + d)</b> = mang nghĩa <i>chủ động, đang diễn ra</i>:<br/>
<span lang="de" class="de">die <u>stark steigenden</u> Preise</span> = những mức giá đang tăng mạnh (= die Preise, die stark steigen).</li>
<li><b>Partizip II</b> = mang nghĩa <i>bị động, đã hoàn thành</i>:<br/>
<span lang="de" class="de">das <u>gestern vom Parlament beschlossene</u> Gesetz</span> = đạo luật đã được Quốc hội thông qua hôm qua.</li>
</ul>
<div class="tip"><b>Mẹo đọc nhanh:</b> Gặp mạo từ <i>der/die/das</i> nhưng mãi chưa thấy danh từ? Hãy nhảy tới <b>danh từ viết hoa ở cuối cụm</b> trước, rồi dịch ngược từ phân từ ra!</div>
<h2>2. Nominalstil (Lối hành văn danh từ hóa)</h2>
<p>Báo chí thích đổi mệnh đề phụ (Verbalstil) thành cụm giới từ + danh từ (Nominalstil):</p>
<ul>
<li><span lang="de">Weil es regnet...</span> → <span lang="de"><b>Wegen des Regens</b>...</span></li>
<li><span lang="de">Nachdem das Gesetz in Kraft getreten ist...</span> → <span lang="de"><b>Nach dem Inkrafttreten des Gesetzes</b>...</span></li>
</ul>
""",
            "footnotes": [],
        },
        {
            "title": "Chương 5: Liên từ kép (Zweiteilige Konnektoren) & Infinitivkonstruktionen",
            "body": """
<h2>1. Liên từ kép hay gặp ở B1–B2</h2>
<table>
<tr><th>Cặp liên từ</th><th>Nghĩa tiếng Việt</th><th>Ví dụ</th></tr>
<tr><td><b>sowohl ... als auch</b></td><td>vừa ... vừa ...</td><td><span lang="de">sowohl Deutsch als auch Englisch</span></td></tr>
<tr><td><b>weder ... noch</b></td><td>không ... cũng không ...</td><td><span lang="de">weder Zeit noch Geld</span></td></tr>
<tr><td><b>entweder ... oder</b></td><td>hoặc ... hoặc ...</td><td><span lang="de">entweder heute oder morgen</span></td></tr>
<tr><td><b>nicht nur ..., sondern auch</b></td><td>không những ... mà còn ...</td><td><span lang="de">nicht nur lesen, sondern auch hören</span></td></tr>
<tr><td><b>zwar ..., aber</b></td><td>tuy rằng ..., nhưng ...</td><td><span lang="de">Es ist zwar schwer, aber machbar.</span></td></tr>
<tr><td><b>je ... desto/umso</b></td><td>càng ... càng ...</td><td><span lang="de">Je mehr ich lese, desto besser verstehe ich.</span></td></tr>
</table>
<h2>2. Cấu trúc nguyên mẫu mở rộng</h2>
<ul>
<li><b>um ... zu + Infinitiv</b> (để mà — cùng chủ ngữ): <span lang="de">Ich nutze den Kindle, <u>um</u> Deutsch <u>zu lernen</u>.</span></li>
<li><b>ohne ... zu + Infinitiv</b> (mà không): <span lang="de">Er ging weg, <u>ohne</u> ein Wort <u>zu sagen</u>.</span></li>
<li><b>anstatt / statt ... zu + Infinitiv</b> (thay vì): <span lang="de"><u>Statt</u> fern<u>zu</u>sehen, lese ich.</span></li>
</ul>
""",
            "footnotes": [],
        },
        {
            "title": "Chương 6: Giới từ Genitiv & n-Deklination",
            "body": """
<h2>1. Giới từ đi với Genitiv (rất phổ biến ở B2)</h2>
<ul>
<li><b>trotz</b> (mặc dù), <b>während</b> (trong khi), <b>wegen</b> (vì), <b>statt/anstatt</b> (thay vì)</li>
<li><b>aufgrund</b> (dựa trên, do), <b>angesichts</b> (trước tình hình), <b>infolge</b> (hậu quả của), <b>innerhalb / außerhalb</b> (bên trong / bên ngoài), <b>mithilfe</b> (nhờ có)</li>
</ul>
<div class="ex"><span lang="de" class="de"><u>Angesichts der hohen Kosten</u> sucht die Regierung nach Lösungen.</span><br/>Trước chi phí cao, chính phủ đang tìm kiếm giải pháp.</div>
<h2>2. n-Deklination (Danh từ yếu giống đực)</h2>
<p>Một nhóm danh từ giống đực (thường chỉ người/động vật, tận cùng <i>-e, -ent, -ant, -ist, -oge</i>) thêm đuôi <b>-n / -en</b> ở TẤT CẢ các cách trừ Nominativ số ít!</p>
<div class="ex"><span lang="de">der Mensch → den/dem/des Mensch<b>en</b></span> · <span lang="de">der Student → den Student<b>en</b></span> · <span lang="de">der Präsident → dem Präsident<b>en</b></span> · <span lang="de">der Herr → den Herr<b>n</b></span>.</div>
""",
            "footnotes": [],
        },
        {
            "title": "Chương 7: Động từ đi kèm giới từ & Funktionsverbgefüge",
            "body": """
<h2>1. Động từ + Giới từ cố định (Verben mit Präpositionen)</h2>
<table>
<tr><th>Cụm động từ</th><th>Cách</th><th>Nghĩa Việt · Anh</th></tr>
<tr><td>warten auf</td><td>+Akk</td><td>chờ đợi · wait for</td></tr>
<tr><td>denken an / sich erinnern an</td><td>+Akk</td><td>nghĩ về / nhớ tới</td></tr>
<tr><td>sich interessieren für</td><td>+Akk</td><td>quan tâm tới</td></tr>
<tr><td>sich freuen auf / über</td><td>+Akk</td><td>mong chờ (tương lai) / vui vì (hiện tại-quá khứ)</td></tr>
<tr><td>abhängen von</td><td>+Dat</td><td>phụ thuộc vào · depend on</td></tr>
<tr><td>teilnehmen an</td><td>+Dat</td><td>tham gia vào · participate in</td></tr>
<tr><td>sprechen über / mit</td><td>+Akk / +Dat</td><td>nói về / nói với</td></tr>
<tr><td>bestehen aus / auf</td><td>+Dat</td><td>gồm có / khăng khăng đòi</td></tr>
</table>
<h2>2. Funktionsverbgefüge (Cụm danh–động từ trong báo chí B2)</h2>
<ul>
<li><b>in Frage kommen</b> = được cân nhắc, phù hợp</li>
<li><b>zur Verfügung stellen / stehen</b> = cung cấp / có sẵn để dùng</li>
<li><b>eine Rolle spielen</b> = đóng một vai trò</li>
<li><b>Kritik üben an (+Dat)</b> = chỉ trích (= kritisieren)</li>
<li><b>eine Entscheidung treffen</b> = đưa ra quyết định (= entscheiden)</li>
<li><b>in Kraft treten</b> = có hiệu lực (luật, quy định)</li>
</ul>
""",
            "footnotes": [],
        },
        {
            "title": "Chương 8: Modalpartikeln, TeKaMoLo & Tạo từ (Wortbildung)",
            "body": """
<h2>1. Tiểu từ tình thái (Modalpartikeln)</h2>
<p>Những từ nhỏ như <b>doch, mal, ja, eben, halt, wohl, eigentlich</b> không làm thay đổi nghĩa logic nhưng tạo sắc thái cảm xúc tự nhiên:</p>
<ul>
<li><b>doch</b>: nhắc điều ai cũng biết, hoặc nhấn mạnh thân thiện (<span lang="de">Komm doch rein!</span> — Cứ vào đi mà!)</li>
<li><b>mal</b>: làm nhẹ lời nhờ vả (<span lang="de">Kannst du mir mal helfen?</span> — Giúp mình một chút nhé?)</li>
<li><b>ja</b>: ngạc nhiên hoặc đồng thuận (<span lang="de">Das ist ja super!</span> — Tuyệt thật đấy!)</li>
<li><b>halt / eben</b>: đành chịu, sự thật là vậy (<span lang="de">Das ist halt so.</span> — Đời nó thế đấy.)</li>
</ul>
<h2>2. Trật tự trạng ngữ: Te-Ka-Mo-Lo</h2>
<p><b>Te</b>mporal (Khi nào) → <b>Ka</b>usal (Tại sao) → <b>Mo</b>dal (Như thế nào) → <b>Lo</b>kal (Ở đâu):</p>
<div class="ex"><span lang="de" class="de">Ich fahre <u>heute</u> (Te) <u>wegen des Regens</u> (Ka) <u>mit dem Bus</u> (Mo) <u>zur Arbeit</u> (Lo).</span></div>
<h2>3. Tiền tố động từ quan trọng (Wortbildung)</h2>
<ul>
<li><b>ver-</b>: làm sai/hết/biến đổi (<span lang="de">verlaufen, verbrauchen, verbessern</span>)</li>
<li><b>be-</b>: biến nội động từ thành ngoại động từ +Akk (<span lang="de">antworten auf → beantworten</span>)</li>
<li><b>ent-</b>: tách bỏ, rời khỏi (<span lang="de">entdecken, entfernen, entstehen</span>)</li>
<li><b>zer-</b>: vỡ vụn, phá hủy (<span lang="de">zerstören, zerbrechen</span>)</li>
</ul>
""",
            "footnotes": [],
        },
    ]


def book3_chapters():
    return [
        {
            "title": "Chương 1: Lộ trình 12 tháng từ giữa A2 lên B2 trên Kindle",
            "body": """
<p>Bạn đang ở <b>giữa A2</b> và mục tiêu là <b>B2</b>. Khoảng cách từ A2 đến B2 cần tích lũy thêm khoảng <b>3.000–3.500 từ vựng chủ động</b> và quen dần với cấu trúc câu phức tạp (Präteritum, Passiv, Konjunktiv I, Partizipialattribute). Chiếc Kindle 10th gen cài KOReader là môi trường học <i>không xao nhãng</i> lý tưởng nhất để đạt điều này.</p>
<table>
<tr><th>Giai đoạn</th><th>Mục tiêu</th><th>Đọc trên Kindle</th><th>Ngữ pháp</th></tr>
<tr><td><b>Tháng 1–3</b><br/>(A2 → B1 sớm)</td><td>Củng cố nền A2, quen Präteritum</td><td>• Báo: <i>Nachrichtenleicht</i> (A2)<br/>• Sách: <i>01 Grimm</i> + <i>02 Hebel</i><br/>• Ngưỡng chú thích: A2 (1500)</td><td>Sách 1 (Chương 1–9)</td></tr>
<tr><td><b>Tháng 4–6</b><br/>(Vững B1)</td><td>Đọc trôi chảy truyện ngắn &amp; DW</td><td>• Báo: <i>Nachrichtenleicht + DW LGN</i><br/>• Sách: <i>03 Storm — Immensee</i><br/>• Ngưỡng chú thích: B1 (3000)</td><td>Ôn Sách 1 + bắt đầu Sách 2 (Ch. 1–3)</td></tr>
<tr><td><b>Tháng 7–9</b><br/>(B1 → B2)</td><td>Đọc báo chính thống &amp; văn học hiện đại</td><td>• Báo: <i>DW LGN + tagesschau.de</i><br/>• Sách: <i>04 Kafka — Die Verwandlung</i></td><td>Sách 2 (Chương 4–8)</td></tr>
<tr><td><b>Tháng 10–12</b><br/>(Đạt chuẩn B2)</td><td>Đọc độc lập, dùng từ điển Đức–Đức</td><td>• Báo: <i>tagesschau + DLF + ZEIT</i><br/>• Sách: <i>05 Hoffmann — Der Sandmann</i><br/>• Ngưỡng chú thích: B2 (6000)</td><td>Luyện đề Đọc Goethe/telc B2</td></tr>
</table>
""",
            "footnotes": [],
        },
        {
            "title": "Chương 2: Thói quen hằng ngày 45 phút với Kindle",
            "body": """
<div class="box">
<b>1. Sáng (15 phút — Đọc báo):</b> Bật WiFi → mở <i>Tools → Deutsch lernen → Tải báo hôm nay</i>. Đọc 2 bài A2 (Nachrichtenleicht) + 1 bài B1 (DW) hoặc B2 (tagesschau). Chạm vào từ gạch chân để xem popup nghĩa Việt–Anh.
</div>
<div class="box">
<b>2. Trưa hoặc tối (20 phút — Đọc tiểu thuyết):</b> Mở cuốn sách trong thư mục <code>Deutsch/1_Bücher/</code>. Đọc <i>Wortschatz trước khi đọc</i> ở đầu chương, sau đó đọc trôi chảy. Chỉ thêm vào <b>Vocabulary Builder</b> khoảng <b>8–12 từ mới/ngày</b> (đừng thêm mọi từ!).
</div>
<div class="box">
<b>3. Trước khi ngủ (10 phút — Ôn tập SRS):</b> Mở <i>Tools → Vocabulary Builder</i> trong KOReader để ôn lại các từ bạn đã tra bằng thuật toán lặp lại ngắt quãng (Spaced Repetition). Khi khóa màn hình, Kindle tự hiện thẻ ngữ pháp tiếng Đức (Screensaver Flashcards)!
</div>
""",
            "footnotes": [],
        },
        {
            "title": "Chương 3: Đọc sâu (Intensive) vs. Đọc rộng (Extensive) & Kết hợp Nghe",
            "body": """
<ul>
<li><b>Đọc sâu (Intensive — 1 bài báo/ngày):</b> Bôi đen câu khó → dùng <i>AI Assistant → Ngữ pháp DE (A2→B2)</i> để phân tích tận gốc cấu trúc câu, cách (Kasus) và thì.</li>
<li><b>Đọc rộng (Extensive — tiểu thuyết):</b> Đừng tra mọi từ lạ! Nếu hiểu 80% ý đoạn văn, hãy đọc tiếp. Chỉ chạm popup chú thích hoặc tra từ điển khi từ đó lặp lại ≥ 2 lần hoặc làm bạn mất mạch truyện.</li>
<li><b>Kết hợp kỹ năng Nghe (trên điện thoại/Ubuntu):</b> Sau khi đọc bài <i>DW Langsam Gesprochene Nachrichten</i> hoặc <i>Nachrichtenleicht</i> trên Kindle, nghe lại đúng bản audio podcast của ngày hôm đó (miễn phí trên trang web DW/Deutschlandfunk). Đọc trước → Nghe sau giúp tai bắt âm tiếng Đức cực nhanh!</li>
</ul>
""",
            "footnotes": [],
        },
        {
            "title": "Chương 4: Sổ tay thao tác KOReader cho người học tiếng Đức",
            "body": """
<table>
<tr><th>Tính năng</th><th>Cách bật / sử dụng trong KOReader</th></tr>
<tr><td><b>Bật popup chú thích</b></td><td>Menu trên → Bánh răng → <i>Document → Show footnotes in popup</i> (bật ON).</td></tr>
<tr><td><b>Tra từ điển Đức–Việt</b></td><td>Nhấn giữ 1 từ → hiện <i>Deutsch-Việt Lernwörterbuch</i> (có der/die/das, 3 dạng động từ, Việt+Anh) + Vuizur DE-EN + Wiktionary DE-DE.</td></tr>
<tr><td><b>Lưu từ vào Flashcard (SRS)</b></td><td>Trong khung từ điển → bật dấu tick <i>Vocabulary Builder</i>. Mở ôn tại <i>Tools → Vocabulary Builder</i>.</td></tr>
<tr><td><b>AI Gia sư tiếng Đức</b></td><td>Bôi đen câu/đoạn → chạm <i>AI Assistant</i> → chọn <i>Ngữ pháp DE</i> / <i>Từ vựng DE</i> / <i>Đơn giản hóa (A2)</i>. (Cần dán Gemini API Key miễn phí vào <code>configuration.lua</code>.)</td></tr>
<tr><td><b>Tải báo 1 chạm</b></td><td><i>Tools → More tools → Deutsch lernen → Tải báo hôm nay</i> (hoặc gán vào Gesture: <i>Gear → Taps and gestures → Gesture manager</i> → chọn <i>Deutsch lernen: Tải báo hôm nay</i>).</td></tr>
<tr><td><b>Màn hình chờ thẻ ngữ pháp</b></td><td><i>Gear → Screen → Sleep screen → Wallpaper → Show random image from folder</i> → chọn thư mục <code>/mnt/us/koreader/screensaver-deutsch</code>.</td></tr>
<tr><td><b>Ngắt dòng tiếng Đức chuẩn</b></td><td>Mở sách → Menu trên → Biểu tượng A (Typography) → <i>Hyphenation → German</i> (tự động nhận khi sách có <code>lang="de"</code>).</td></tr>
</table>
""",
            "footnotes": [],
        },
        {
            "title": "Chương 5: Mốc kiểm tra hướng tới kỳ thi Goethe / telc B1 & B2",
            "body": """
<ul>
<li><b>Mốc B1 (sau ~5–6 tháng):</b> Đọc hết <i>Grimm, Hebel, Immensee</i>; hiểu ≥85% bài <i>Nachrichtenleicht</i> và ≥70% <i>DW LGN</i> mà không cần dịch từng chữ; thuộc chắc 4 cách, Perfekt/Präteritum và mệnh đề phụ.</li>
<li><b>Mốc B2 (sau ~10–12 tháng):</b> Đọc <i>Die Verwandlung</i> và <i>tagesschau.de</i> hằng ngày; nhận diện ngay <i>Konjunktiv I, Passiv, Partizipialattribute</i>; chuyển dần sang tra từ điển đơn ngữ <i>Deutsch-Wiktionary-Monolingual</i>.</li>
</ul>
""",
            "footnotes": [],
        },
    ]


def build_grammar_cards():
    cards = [
        {"id": "c01", "title": "Quy tắc giống: der ■ (Maskulinum)", "level": "A2",
         "rows": [["Hậu tố", "Ví dụ"], ["-er (người/máy)", "der Lehrer, der Computer"], ["-ling / -ig / -ich", "der Frühling, der Honig"], ["-ismus / -or", "der Optimismus, der Motor"], ["Ngày/Tháng/Mùa", "der Montag, der Mai, der Winter"]],
         "note_vi": "Đa số từ chỉ nam giới, thời tiết (der Regen, der Wind) và đồ uống có cồn (trừ das Bier) là der ■."},
        {"id": "c02", "title": "Quy tắc giống: die ● (Femininum)", "level": "A2",
         "rows": [["Hậu tố", "Ví dụ"], ["-ung / -heit / -keit", "die Zeitung, die Freiheit"], ["-schaft / -tion", "die Freundschaft, die Nation"], ["-tät / -ik / -ei", "die Universität, die Musik"], ["-in (nữ) / -e (đa số)", "die Ärztin, die Lampe"]],
         "note_vi": "100% danh từ tận cùng -ung, -heit, -keit, -schaft, -tion, -tät là die ●!"},
        {"id": "c03", "title": "Quy tắc giống: das ▲ (Neutrum)", "level": "A2",
         "rows": [["Hậu tố / Nhóm", "Ví dụ"], ["-chen / -lein", "das Mädchen, das Büchlein"], ["-ment / -um / -tum", "das Dokument, das Studium"], ["Động từ → Danh từ", "das Lesen, das Essen"], ["Tiền tố Ge- (đa số)", "das Gebäude, das Gespräch"]],
         "note_vi": "Mọi từ có đuôi thu nhỏ -chen / -lein LUÔN là das ▲, bất kể nghĩa tự nhiên."},
        {"id": "c04", "title": "4 Cách: Mạo từ xác định", "level": "A2",
         "rows": [["Cách", "der ■", "die ●", "das ▲ / Pl"], ["Nom", "der", "die", "das / die"], ["Akk", "den", "die", "das / die"], ["Dat", "dem", "der", "dem / den+n"], ["Gen", "des+s", "der", "des+s / der"]],
         "note_vi": "Akk chỉ đổi giống đực (der → den). Dat số nhiều thêm -n vào danh từ!"},
        {"id": "c05", "title": "Giới từ + Akkusativ (Cách 4)", "level": "A2",
         "rows": [["Giới từ", "Nghĩa Việt", "Ví dụ"], ["für", "cho, vì", "für den Freund"], ["um", "vào lúc / quanh", "um 8 Uhr"], ["durch", "xuyên qua", "durch den Park"], ["gegen", "chống lại / khoảng", "gegen die Wand"], ["ohne / bis", "không có / đến", "ohne mich"]],
         "note_vi": "Mẹo nhớ: FUDGO + bis (für, um, durch, gegen, ohne, bis)."},
        {"id": "c06", "title": "Giới từ + Dativ (Cách 3)", "level": "A2",
         "rows": [["Giới từ", "Nghĩa", "Ví dụ"], ["aus / bei", "từ / tại", "aus dem Haus, beim Arzt"], ["mit / nach", "với / sau, tới", "mit dem Bus, nach Hause"], ["seit / von", "từ (thời gian) / của", "seit einem Jahr, vom Bahnhof"], ["zu / gegenüber", "tới / đối diện", "zur Schule, dem Park gegenüber"]],
         "note_vi": "Bài vè kinh điển: Aus – bei – mit – nach – seit – von – zu, immer mit dem Dativ du!"},
        {"id": "c07", "title": "Wechselpräpositionen (Akk / Dat)", "level": "A2",
         "rows": [["Câu hỏi", "Cách", "Ví dụ"], ["Wohin? (Đi đâu)", "+ Akk", "Ich gehe in den Park."], ["Wo? (Ở đâu)", "+ Dat", "Ich bin im (=in dem) Park."], ["9 giới từ:", "an, auf, hinter, in,", "neben, über, unter, vor, zwischen"]],
         "note_vi": "Động từ đặt/để (legen, stellen, setzen) + Akk; nằm/đứng/ngồi (liegen, stehen, sitzen) + Dat."},
        {"id": "c08", "title": "Giới từ + Genitiv (B1–B2)", "level": "B1",
         "rows": [["Giới từ", "Nghĩa Việt", "Ví dụ"], ["trotz", "mặc dù", "trotz des Regens"], ["während", "trong suốt", "während der Pause"], ["wegen", "bởi vì", "wegen des Wetters"], ["statt / aufgrund", "thay vì / do", "aufgrund der Lage"]],
         "note_vi": "Cực kỳ hay gặp trong báo tagesschau và văn viết B2."},
        {"id": "c09", "title": "Động từ mạnh hay gặp (Nhóm 1)", "level": "A2",
         "rows": [["Infinitiv", "Präteritum", "Partizip II", "Nghĩa"], ["gehen", "ging", "ist gegangen", "đi"], ["kommen", "kam", "ist gekommen", "đến"], ["sehen", "sah", "hat gesehen", "nhìn"], ["nehmen", "nahm", "hat genommen", "lấy"], ["geben", "gab", "hat gegeben", "cho"]],
         "note_vi": "Präteritum là thì kể chuyện chính trong tiểu thuyết & báo Đức."},
        {"id": "c10", "title": "Động từ mạnh hay gặp (Nhóm 2)", "level": "A2",
         "rows": [["Infinitiv", "Präteritum", "Partizip II", "Nghĩa"], ["sprechen", "sprach", "hat gesprochen", "nói"], ["finden", "fand", "hat gefunden", "tìm thấy"], ["schreiben", "schrieb", "hat geschrieben", "viết"], ["lesen", "las", "hat gelesen", "đọc"], ["bleiben", "blieb", "ist geblieben", "ở lại"]],
         "note_vi": "Nhớ: bleiben luôn đi với trợ động từ 'sein' ở Perfekt!"},
        {"id": "c11", "title": "Động từ mạnh hay gặp (Nhóm 3)", "level": "B1",
         "rows": [["Infinitiv", "Präteritum", "Partizip II", "Nghĩa"], ["stehen", "stand", "hat gestanden", "đứng"], ["liegen", "lag", "hat gelegen", "nằm"], ["sitzen", "saß", "hat gesessen", "ngồi"], ["ziehen", "zog", "hat/ist gezogen", "kéo/chuyển"], ["tragen", "trug", "hat getragen", "mang/mặc"]],
         "note_vi": "Đừng nhầm legen (đặt, quy tắc: legte/gelegt) với liegen (nằm, lag/gelegen)."},
        {"id": "c12", "title": "Động từ khuyết thiếu (Modalverben)", "level": "A2",
         "rows": [["Infinitiv", "er/sie", "Präteritum", "Nghĩa"], ["können", "kann", "konnte", "có thể"], ["müssen", "muss", "musste", "phải"], ["dürfen", "darf", "durfte", "được phép"], ["sollen", "soll", "sollte", "nên"], ["wollen", "will", "wollte", "muốn"]],
         "note_vi": "Modalverben ở Präteritum KHÔNG có dấu umlaut (konnte, musste, durfte)."},
        {"id": "c13", "title": "Chia đuôi tính từ sau der/die/das", "level": "A2",
         "rows": [["Cách", "der ■", "die ●", "das ▲ / Pl"], ["Nom", "-e", "-e", "-e / -en"], ["Akk", "-en", "-e", "-e / -en"], ["Dat", "-en", "-en", "-en / -en"], ["Gen", "-en", "-en", "-en / -en"]],
         "note_vi": "Chỉ có 5 ô là -e (Nom số ít + Akk f/n), TẤT CẢ 11 ô còn lại đều là -en!"},
        {"id": "c14", "title": "Chia đuôi tính từ sau ein/mein/kein", "level": "A2",
         "rows": [["Cách", "m", "f", "n / Pl"], ["Nom", "-er", "-e", "-es / -en"], ["Akk", "-en", "-e", "-es / -en"], ["Dat", "-en", "-en", "-en / -en"], ["Gen", "-en", "-en", "-en / -en"]],
         "note_vi": "ein/kein không chỉ rõ giống đực/trung nên tính từ gánh -er (m) và -es (n)."},
        {"id": "c15", "title": "Trật tự câu: Hauptsatz vs Nebensatz", "level": "A2",
         "rows": [["Loại câu", "Vị trí động từ chia"], ["Hauptsatz (câu chính)", "Vị trí số 2 (V2)"], ["Satzklammer", "P.II / Infinitiv / tiền tố tách ở CUỐI"], ["Nebensatz (weil, dass...)", "Động từ chia ở CUỐI CÙNG"], ["Nebensatz đứng đầu", "Động từ câu chính ngay sau dấu phẩy"]],
         "note_vi": "Ví dụ: Weil ich müde bin, gehe ich früh ins Bett. (Động từ kẹp sát dấu phẩy!)"},
        {"id": "c16", "title": "Konjunktiv II (Giả định & Lịch sự)", "level": "B1",
         "rows": [["Động từ", "Konjunktiv II", "Ví dụ"], ["haben", "hätte", "Wenn ich Zeit hätte..."], ["sein", "wäre", "Das wäre toll!"], ["können", "könnte", "Könnten Sie mir helfen?"], ["müssen / sollen", "müsste / sollte", "Du solltest mehr lesen."], ["Động từ thường", "würde + Inf.", "Ich würde gern fahren."]],
         "note_vi": "Quá khứ giả định: hätte/wäre + Partizip II (Ich hätte das gewusst)."},
        {"id": "c17", "title": "Konjunktiv I (Đọc báo — Trích dẫn)", "level": "B2",
         "rows": [["Indikativ", "Konjunktiv I", "Nghĩa báo chí"], ["er ist", "er sei", "(ông ấy nói) là..."], ["sie hat", "sie habe", "(bà ấy nói) có..."], ["es gibt", "es gebe", "(cho biết) có..."], ["man kann", "man könne", "(nói rằng) có thể..."], ["es wird", "es werde", "(dự báo) sẽ..."]],
         "note_vi": "Báo tagesschau dùng Konjunktiv I để giữ trung lập khi tường thuật lời phát biểu."},
        {"id": "c18", "title": "Câu bị động (Passiv)", "level": "B1",
         "rows": [["Thì", "Công thức", "Ví dụ"], ["Präsens", "wird + P.II", "Das Haus wird gebaut."], ["Präteritum", "wurde + P.II", "Das Haus wurde gebaut."], ["Perfekt", "ist + P.II + worden", "Es ist gebaut worden."], ["Modalverb", "muss + P.II + werden", "Es muss gemacht werden."]],
         "note_vi": "Zustandspassiv (trạng thái kết quả): Das Fenster ist geöffnet."},
        {"id": "c19", "title": "Liên từ kép (Zweiteilige Konnektoren)", "level": "B2",
         "rows": [["Cặp liên từ", "Nghĩa tiếng Việt"], ["sowohl ... als auch", "vừa ... vừa ..."], ["weder ... noch", "không ... cũng không ..."], ["entweder ... oder", "hoặc ... hoặc ..."], ["zwar ..., aber", "tuy ..., nhưng ..."], ["je ..., desto ...", "càng ..., càng ..."]],
         "note_vi": "Sau 'je' là mệnh đề phụ (động từ cuối); sau 'desto' động từ đứng ngay sau tính từ so sánh!"},
        {"id": "c20", "title": "Cụm phân từ (Partizipialattribute)", "level": "B2",
         "rows": [["Loại", "Nghĩa", "Ví dụ"], ["Partizip I (+d)", "Chủ động, đang", "die steigenden Preise"], ["Partizip II", "Bị động, đã", "der geschriebene Brief"], ["Mẹo đọc báo:", "Tìm danh từ cuối cụm", "rồi dịch ngược lại!"]],
         "note_vi": "das gestern beschlossene Gesetz = đạo luật được thông qua hôm qua."},
        {"id": "c21", "title": "Tiền tố tách vs. Không tách", "level": "A2",
         "rows": [["Loại", "Tiền tố", "Partizip II"], ["Tách được", "ab, an, auf, aus, ein, mit, vor, zu, zurück", "có -ge- ở giữa (angekommen)"], ["Không tách", "be-, emp-, ent-, er-, ge-, miss-, ver-, zer-", "KHÔNG có ge- (verstanden)"]],
         "note_vi": "Mẹo: tiền tố tách luôn mang trọng âm khi phát âm (ÁNkommen vs. verSTÉHEN)."},
        {"id": "c22", "title": "Động từ + Giới từ thiết yếu (1)", "level": "B1",
         "rows": [["Cụm động từ", "Cách", "Nghĩa"], ["warten auf", "+Akk", "chờ đợi"], ["denken an", "+Akk", "nghĩ về"], ["sich interessieren für", "+Akk", "quan tâm tới"], ["sich freuen auf", "+Akk", "mong chờ (tương lai)"], ["sich freuen über", "+Akk", "vui vì (đã/đang có)"]],
         "note_vi": "Đặt câu hỏi cho vật: worauf? woran? wofür? worüber?"},
        {"id": "c23", "title": "Động từ + Giới từ thiết yếu (2)", "level": "B1",
         "rows": [["Cụm động từ", "Cách", "Nghĩa"], ["teilnehmen an", "+Dat", "tham gia vào"], ["abhängen von", "+Dat", "phụ thuộc vào"], ["träumen von", "+Dat", "mơ về"], ["gehören zu", "+Dat", "thuộc về"], ["bestehen aus", "+Dat", "bao gồm"]],
         "note_vi": "Đặt câu hỏi cho người: auf wen? an wen? mit wem? von wem?"},
        {"id": "c24", "title": "n-Deklination (Danh từ yếu giống đực)", "level": "B2",
         "rows": [["Danh từ", "Akk/Dat/Gen Sg", "Nghĩa"], ["der Mensch", "den/dem/des Menschen", "con người"], ["der Student", "den Studenten", "sinh viên"], ["der Präsident", "dem Präsidenten", "tổng thống"], ["der Nachbar", "den Nachbarn", "hàng xóm"], ["der Name", "des Namens (!)", "tên"]],
         "note_vi": "Đừng nhầm 'den Menschen' (số ít Akk) với số nhiều! Hãy nhìn mạo từ đi kèm."},
        {"id": "c25", "title": "Funktionsverbgefüge (Báo chí B2)", "level": "B2",
         "rows": [["Cụm danh–động từ", "Nghĩa tương đương"], ["eine Entscheidung treffen", "entscheiden (quyết định)"], ["Kritik üben an (+Dat)", "kritisieren (chỉ trích)"], ["zur Verfügung stellen", "anbieten (cung cấp)"], ["in Kraft treten", "gültig werden (có hiệu lực)"], ["eine Rolle spielen", "wichtig sein (đóng vai trò)"]],
         "note_vi": "Xuất hiện hầu như mỗi ngày trên tagesschau.de và DW."},
        {"id": "c26", "title": "Tiểu từ tình thái (Modalpartikeln)", "level": "B2",
         "rows": [["Từ", "Sắc thái", "Ví dụ"], ["doch", "nhắc lại / thân thiện", "Komm doch mal vorbei!"], ["mal", "nhẹ nhàng, lịch sự", "Schau mal her!"], ["ja", "ngạc nhiên / đồng tình", "Das ist ja toll!"], ["halt / eben", "đành chịu, hiển nhiên", "Das ist halt so."], ["wohl", "có lẽ, chắc là", "Er ist wohl krank."]],
         "note_vi": "Modalpartikeln không mang trọng âm và luôn đứng ở giữa câu (Mittelfeld)."},
        {"id": "c27", "title": "Trật tự trạng ngữ: Te-Ka-Mo-Lo", "level": "B1",
         "rows": [["Thứ tự", "Loại", "Câu hỏi"], ["1. Te", "Temporal (Thời gian)", "Wann? Wie lange?"], ["2. Ka", "Kausal (Nguyên nhân)", "Warum? Weshalb?"], ["3. Mo", "Modal (Cách thức)", "Wie? Womit?"], ["4. Lo", "Lokal (Nơi chốn)", "Wo? Wohin?"]],
         "note_vi": "Ich fahre heute (Te) wegen des Regens (Ka) mit dem Bus (Mo) nach Hause (Lo)."},
        {"id": "c28", "title": "wenn vs. als vs. wann", "level": "A2",
         "rows": [["Từ", "Cách dùng", "Ví dụ"], ["wann?", "Câu hỏi thời gian", "Wann kommst du?"], ["als", "1 lần trong quá khứ", "Als ich 10 war..."], ["wenn", "Hiện tại/Tương lai/Lặp lại/Nếu", "Immer wenn es regnet..."]],
         "note_vi": "Lỗi phổ biến nhất ở A2: quá khứ 1 lần duy nhất LUÔN dùng 'als', không dùng 'wenn'!"},
        {"id": "c29", "title": "Đại từ quan hệ (Relativpronomen)", "level": "B1",
         "rows": [["Cách", "m", "f", "n / Pl"], ["Nom", "der", "die", "das / die"], ["Akk", "den", "die", "das / die"], ["Dat", "dem", "der", "dem / denen!"], ["Gen", "dessen!", "deren!", "dessen! / deren!"]],
         "note_vi": "Chỉ 3 ô khác mạo từ thường: Dativ Pl (denen) và Genitiv (dessen, deren)."},
        {"id": "c30", "title": "Từ nối báo chí B2 (Redemittel)", "level": "B2",
         "rows": [["Tiếng Đức", "Nghĩa Việt · Anh"], ["jedoch / allerdings", "tuy nhiên · however"], ["deshalb / daher / folglich", "do đó · therefore"], ["dennoch / trotzdem", "tuy vậy · nevertheless"], ["hingegen / dagegen", "ngược lại · on the other hand"], ["zudem / außerdem", "hơn nữa · furthermore"]],
         "note_vi": "Chú ý vị trí động từ: các từ này là trạng từ nối → kéo động từ ngay sau nó (V2)!"},
    ]
    CARDS_JSON.parent.mkdir(parents=True, exist_ok=True)
    CARDS_JSON.write_text(json.dumps(cards, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(cards)} grammar cards -> {CARDS_JSON}")


def main():
    books = [
        (OUT_DIR / "01_Ngu_Phap_Tieng_Duc_A2_B1.epub",
         "Ngữ pháp tiếng Đức A2 → B1",
         "Sổ tay ngữ pháp thực hành cho người Việt — Tối ưu cho Kindle & KOReader",
         "vi", book1_chapters()),
        (OUT_DIR / "02_Ngu_Phap_Tieng_Duc_B1_B2.epub",
         "Ngữ pháp tiếng Đức B1 → B2",
         "Chinh phục cấu trúc báo chí & văn học Đức (Passiv, Konjunktiv I, Partizipialattribute)",
         "vi", book2_chapters()),
        (OUT_DIR / "03_Lo_Trinh_A2_B2_Va_Huong_Dan_Kindle.epub",
         "Lộ trình A2 → B2 & Sổ tay Kindle",
         "Kế hoạch 12 tháng học tiếng Đức hiệu quả trên Kindle 10th gen + KOReader",
         "vi", book3_chapters()),
    ]
    for path, title, sub, lang, chs in books:
        make_epub(path, title, sub, lang, chs)
        print(f"Built {path.name} ({path.stat().st_size // 1024} KB, {len(chs)} chapters)")
        res = subprocess.run(["java", "-jar", str(EPUBCHECK), str(path)], capture_output=True, text=True)
        last = [l for l in (res.stdout + "\n" + res.stderr).splitlines() if "Messages:" in l or "ERROR" in l]
        print("  EPUBCheck:", " | ".join(last[-3:]))

    build_grammar_cards()


if __name__ == "__main__":
    main()
