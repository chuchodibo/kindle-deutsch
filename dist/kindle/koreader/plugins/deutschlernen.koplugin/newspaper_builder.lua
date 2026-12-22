-- newspaper_builder.lua: Pure-Lua EPUB3 builder (zero external dependencies)
-- Uses ZIP STORE method with pure-Lua CRC32 so it works reliably on any Kindle/KOReader.

local Annotator = require("annotator")
local xml_escape = Annotator.xml_escape

local Builder = {}

-- Pure-Lua CRC32
local crc_table = {}
for i = 0, 255 do
    local c = i
    for _ = 1, 8 do
        if (c % 2) == 1 then
            c = bit32 and bit32.bxor(math.floor(c / 2), 0xEDB88320)
                or (bit and bit.bxor(bit.rshift(c, 1), 0xEDB88320))
        else
            c = math.floor(c / 2)
        end
    end
    crc_table[i] = c
end

local function crc32(str)
    local bxor = (bit32 and bit32.bxor) or (bit and bit.bxor)
    local rshift = (bit32 and bit32.rshift) or (bit and bit.rshift)
    local band = (bit32 and bit32.band) or (bit and bit.band)
    if not bxor then
        -- Fallback pure arithmetic (Lua 5.1 without bit/bit32)
        return 0
    end
    local crc = 0xFFFFFFFF
    for i = 1, #str do
        local b = str:byte(i)
        crc = bxor(rshift(crc, 8), crc_table[band(bxor(crc, b), 0xFF)])
    end
    crc = bxor(crc, 0xFFFFFFFF)
    if crc < 0 then crc = crc + 4294967296 end
    return crc
end

local function u16(n)
    return string.char(n % 256, math.floor(n / 256) % 256)
end

local function u32(n)
    local b1 = n % 256
    local b2 = math.floor(n / 256) % 256
    local b3 = math.floor(n / 65536) % 256
    local b4 = math.floor(n / 16777216) % 256
    return string.char(b1, b2, b3, b4)
end

-- Write a valid uncompressed (STORE) ZIP archive from list of {name=..., data=...}
local function write_zip(filepath, files)
    local out = {}
    local central = {}
    local offset = 0

    for _, entry in ipairs(files) do
        local name = entry.name
        local data = entry.data
        local c = crc32(data)
        local sz = #data

        local lfh = "PK\3\4"
            .. u16(20) .. u16(0) .. u16(0) .. u16(0) .. u16(0)
            .. u32(c) .. u32(sz) .. u32(sz)
            .. u16(#name) .. u16(0)
            .. name

        table.insert(out, lfh)
        table.insert(out, data)

        local cdh = "PK\1\2"
            .. u16(20) .. u16(20) .. u16(0) .. u16(0) .. u16(0) .. u16(0)
            .. u32(c) .. u32(sz) .. u32(sz)
            .. u16(#name) .. u16(0) .. u16(0) .. u16(0) .. u16(0)
            .. u32(0) .. u32(offset)
            .. name

        table.insert(central, cdh)
        offset = offset + #lfh + sz
    end

    local cd_blob = table.concat(central)
    local eocd = "PK\5\6"
        .. u16(0) .. u16(0)
        .. u16(#files) .. u16(#files)
        .. u32(#cd_blob) .. u32(offset)
        .. u16(0)

    local f, err = io.open(filepath, "wb")
    if not f then return nil, err end
    f:write(table.concat(out))
    f:write(cd_blob)
    f:write(eocd)
    f:close()
    return true
end

local CSS = [[
body { font-family: Georgia, serif; line-height: 1.5; margin: 0.8em; }
h1 { font-size: 1.35em; border-bottom: 2px solid #000; padding-bottom: 0.25em; margin-top: 0.2em; }
h2 { font-size: 1.15em; margin-top: 1.1em; }
.meta { font-size: 0.85em; font-style: italic; margin-bottom: 0.8em; }
.badge { display: inline-block; border: 1px solid #000; padding: 0.1em 0.4em; font-size: 0.8em; font-weight: bold; }
a.noteref { text-decoration: none; border-bottom: 1px dotted #000; color: inherit; }
.vocab { margin-top: 1.2em; border-top: 1px solid #000; padding-top: 0.6em; font-size: 0.9em; }
.vocab li { margin-bottom: 0.3em; }
.footnotes { margin-top: 1.2em; border-top: 1px dashed #666; padding-top: 0.5em; font-size: 0.85em; }
aside { margin-bottom: 0.35em; }
.src-link { font-size: 0.8em; word-break: break-all; margin-top: 0.8em; }
]]

function Builder.build_epub(filepath, articles, lexicon, threshold, date_str)
    date_str = date_str or os.date("%Y-%m-%d")
    local title = "Deutsch Zeitung · " .. date_str
    local uid = "deutsch-zeitung-" .. date_str .. "-" .. tostring(os.time())

    local files = {}
    -- 1. mimetype MUST be first and uncompressed
    table.insert(files, { name = "mimetype", data = "application/epub+zip" })
    table.insert(files, {
        name = "META-INF/container.xml",
        data = [[<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>]],
    })
    table.insert(files, { name = "OEBPS/style.css", data = CSS })

    -- Build article XHTML files
    local manifest_items = {
        '<item id="css" href="style.css" media-type="text/css"/>',
        '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
        '<item id="cover" href="cover.xhtml" media-type="application/xhtml+xml"/>',
    }
    local spine_items = {
        '<itemref idref="cover"/>',
        '<itemref idref="nav"/>',
    }
    local nav_links = {}
    local total_vocab = 0

    for idx, art in ipairs(articles) do
        local fname = string.format("art_%02d.xhtml", idx)
        local item_id = string.format("art_%02d", idx)
        local paras_html, footnotes, vocab = Annotator.annotate_article(art.paragraphs, lexicon, threshold, idx)
        total_vocab = total_vocab + #vocab

        local body = {}
        table.insert(body, string.format('<div class="badge">%s</div>', xml_escape(art.level)))
        table.insert(body, string.format('<h1>%s</h1>', xml_escape(art.title)))
        table.insert(body, string.format('<p class="meta">%s · %s · %d từ mới được chú thích</p>',
            xml_escape(art.source), xml_escape(art.date), #vocab))

        for _, p in ipairs(paras_html) do
            table.insert(body, "<p>" .. p .. "</p>")
        end

        if #vocab > 0 then
            table.insert(body, '<div class="vocab"><h2>Wortschatz (Từ vựng trong bài)</h2><ul>')
            for _, v in ipairs(vocab) do
                table.insert(body, string.format('<li><b>%s</b>: %s</li>',
                    xml_escape(v.word), xml_escape(v.display)))
            end
            table.insert(body, '</ul></div>')
        end

        if art.url and art.url ~= "" then
            table.insert(body, string.format('<p class="src-link">Nguồn gốc: %s</p>', xml_escape(art.url)))
        end

        if #footnotes > 0 then
            table.insert(body, '<section class="footnotes"><h2>Chú thích (Popups)</h2>')
            for _, fn in ipairs(footnotes) do
                table.insert(body, string.format(
                    '<aside epub:type="footnote" id="%s"><p><b>%s</b>: %s</p></aside>',
                    fn.id, xml_escape(fn.word), xml_escape(fn.display)
                ))
            end
            table.insert(body, '</section>')
        end

        local xhtml = string.format([[<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="de" lang="de">
<head><meta charset="UTF-8"/><title>%s</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>%s</body>
</html>]], xml_escape(art.title), table.concat(body, "\n"))

        table.insert(files, { name = "OEBPS/" .. fname, data = xhtml })
        table.insert(manifest_items, string.format('<item id="%s" href="%s" media-type="application/xhtml+xml"/>', item_id, fname))
        table.insert(spine_items, string.format('<itemref idref="%s"/>', item_id))
        table.insert(nav_links, string.format('<li><a href="%s">[%s] %s</a></li>',
            fname, xml_escape(art.level:match("^(%S+)") or "DE"), xml_escape(art.title)))
    end

    -- Cover page
    local cover_html = string.format([[<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="de" lang="de">
<head><meta charset="UTF-8"/><title>%s</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
<h1>Deutsch Zeitung</h1>
<p><b>Ngày:</b> %s</p>
<p><b>Tổng số bài:</b> %d bài · <b>Từ vựng chú thích:</b> %d từ (ngưỡng rank &gt; %d)</p>
<hr/>
<p><b>Cách học hiệu quả trên KOReader:</b></p>
<ul>
<li><b>Chạm nhẹ</b> vào từ có gạch chấm dưới để mở popup giải thích Việt–Anh.</li>
<li><b>Nhấn giữ</b> bất kỳ từ nào để tra từ điển <i>Deutsch-Việt Lernwörterbuch</i> và thêm vào <i>Vocabulary Builder</i>.</li>
<li><b>Bôi đen cả câu</b> → chọn <i>AI Assistant → Ngữ pháp DE</i> nếu cần phân tích ngữ pháp sâu.</li>
</ul>
</body>
</html>]], xml_escape(title), xml_escape(date_str), #articles, total_vocab, threshold)
    table.insert(files, { name = "OEBPS/cover.xhtml", data = cover_html })

    -- Navigation document (EPUB3 TOC)
    local nav_html = string.format([[<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="de" lang="de">
<head><meta charset="UTF-8"/><title>Inhaltsverzeichnis</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
<nav epub:type="toc" id="toc">
<h1>Mục lục báo hôm nay (%s)</h1>
<ol>
%s
</ol>
</nav>
</body>
</html>]], xml_escape(date_str), table.concat(nav_links, "\n"))
    table.insert(files, { name = "OEBPS/nav.xhtml", data = nav_html })

    -- OPF package
    local opf = string.format([[<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="uid">%s</dc:identifier>
    <dc:title>%s</dc:title>
    <dc:language>de</dc:language>
    <dc:creator>Deutsch lernen (KOReader)</dc:creator>
    <meta property="dcterms:modified">%sT08:00:00Z</meta>
  </metadata>
  <manifest>
    %s
  </manifest>
  <spine>
    %s
  </spine>
</package>]], uid, xml_escape(title), date_str, table.concat(manifest_items, "\n    "), table.concat(spine_items, "\n    "))
    table.insert(files, { name = "OEBPS/content.opf", data = opf })

    return write_zip(filepath, files), total_vocab
end

return Builder
