-- annotator.lua: Tokenizes German UTF-8 text and attaches EPUB3 popup footnotes
-- for words above the learner's frequency rank threshold.

local Annotator = {}

local function xml_escape(s)
    if not s then return "" end
    return (s:gsub("&", "&amp;")
             :gsub("<", "&lt;")
             :gsub(">", "&gt;")
             :gsub('"', "&quot;"))
end

-- Check if byte at pos starts a German word character (ASCII letter or UTF-8 ÄÖÜäöüß)
local function is_word_char(s, i)
    local b = s:byte(i)
    if not b then return false, 0 end
    if (b >= 65 and b <= 90) or (b >= 97 and b <= 122) then
        return true, 1
    end
    if b == 0xC3 then
        local b2 = s:byte(i + 1)
        -- Ä(84) Ö(96) Ü(9C) ß(9F) ä(A4) ö(B6) ü(BC)
        if b2 == 0x84 or b2 == 0x96 or b2 == 0x9C or b2 == 0x9F
            or b2 == 0xA4 or b2 == 0xB6 or b2 == 0xBC then
            return true, 2
        end
    end
    return false, 0
end

-- Annotate an article's paragraphs.
-- Returns: annotated_paragraphs (HTML strings), footnotes ({id, word, display}), vocab_list ({word, lemma, display})
function Annotator.annotate_article(paragraphs, lexicon, threshold, article_idx)
    threshold = threshold or 1500
    local seen_lemmas = {}
    local footnotes = {}
    local vocab_list = {}
    local out_paras = {}
    local fn_counter = 0

    for _, para in ipairs(paragraphs) do
        local out = {}
        local i = 1
        local n = #para
        local plain_start = 1

        while i <= n do
            local ok, step = is_word_char(para, i)
            if ok then
                if i > plain_start then
                    table.insert(out, xml_escape(para:sub(plain_start, i - 1)))
                end
                local wstart = i
                i = i + step
                while i <= n do
                    local ok2, step2 = is_word_char(para, i)
                    if not ok2 then break end
                    i = i + step2
                end
                local word = para:sub(wstart, i - 1)
                plain_start = i

                local annotated = false
                if lexicon and #word >= 3 then
                    local entry = lexicon:lookup(word)
                    if entry and entry.rank > threshold and not seen_lemmas[entry.lemma] then
                        seen_lemmas[entry.lemma] = true
                        fn_counter = fn_counter + 1
                        local fn_id = string.format("fn_%d_%d", article_idx, fn_counter)
                        local ref_id = string.format("ref_%d_%d", article_idx, fn_counter)
                        table.insert(out, string.format(
                            '<a epub:type="noteref" class="noteref" href="#%s" id="%s">%s</a>',
                            fn_id, ref_id, xml_escape(word)
                        ))
                        table.insert(footnotes, {
                            id = fn_id,
                            ref_id = ref_id,
                            word = word,
                            display = entry.display,
                        })
                        table.insert(vocab_list, {
                            word = word,
                            lemma = entry.lemma,
                            display = entry.display,
                        })
                        annotated = true
                    end
                end
                if not annotated then
                    table.insert(out, xml_escape(word))
                end
            else
                i = i + 1
            end
        end

        if plain_start <= n then
            table.insert(out, xml_escape(para:sub(plain_start, n)))
        end
        table.insert(out_paras, table.concat(out))
    end

    return out_paras, footnotes, vocab_list
end

Annotator.xml_escape = xml_escape
return Annotator
