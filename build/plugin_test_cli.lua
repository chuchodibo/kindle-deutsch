-- test_cli.lua: Standalone LuaJIT test against LIVE German news feeds
local plugin_dir = "/home/antigravity/kindle-deutsch/dist/kindle/koreader/plugins/deutschlernen.koplugin/"
package.path = plugin_dir .. "?.lua;" .. package.path

local https = require("ssl.https")
local ltn12 = require("ltn12")
local Lexicon = require("lexicon")
local Sources = require("sources")
local Builder = require("newspaper_builder")

local function http_get(url, depth)
    depth = depth or 0
    if depth > 5 then return nil end
    local chunks = {}
    local ok, code, headers = https.request{
        url = url,
        sink = ltn12.sink.table(chunks),
        headers = { ["User-Agent"] = "KOReader-DeutschLernen/1.0" },
    }
    local status = tonumber(code)
    if ok and status and (status == 301 or status == 302 or status == 303 or status == 307 or status == 308) and headers then
        local loc = headers["location"] or headers["Location"]
        if loc and loc ~= "" then
            if loc:sub(1, 1) == "/" then
                local origin = url:match("^(https?://[^/]+)")
                if origin then loc = origin .. loc end
            end
            return http_get(loc, depth + 1)
        end
    end
    if ok and status and status >= 200 and status < 400 then
        return table.concat(chunks)
    end
    io.stderr:write("HTTP FAIL: " .. tostring(url) .. " code=" .. tostring(code) .. "\n")
    return nil
end

local articles = {}
for _, src in ipairs({
    { "Nachrichtenleicht", Sources.fetch_nachrichtenleicht, 2 },
    { "DW LGN", Sources.fetch_dw_lgn, 1 },
    { "tagesschau", Sources.fetch_tagesschau, 2 },
}) do
    local res = src[2](http_get, src[3])
    print(string.format("[%s] fetched %d articles", src[1], #res))
    for _, a in ipairs(res) do
        print("   - " .. a.title .. " (" .. #a.paragraphs .. " paras)")
        table.insert(articles, a)
    end
end

local lex_path = "/home/antigravity/kindle-deutsch/data/lexicon/gloss_compact.tsv"
local lex = Lexicon.open(lex_path)
if lex then
    print("Loaded lexicon: " .. lex_path .. " (" .. lex.size .. " bytes)")
else
    print("WARNING: lexicon not ready yet, building unannotated test EPUB")
end

local out_path = "/home/antigravity/kindle-deutsch/dist/kindle/documents/Deutsch/3_Zeitung/Sample_Zeitung.epub"
os.execute("mkdir -p /home/antigravity/kindle-deutsch/dist/kindle/documents/Deutsch/3_Zeitung")
local ok, total_vocab = Builder.build_epub(out_path, articles, lex, 1500, os.date("%Y-%m-%d"))
if lex then lex:close() end
print(string.format("Built EPUB: ok=%s, articles=%d, vocab_annotated=%d -> %s", tostring(ok), #articles, total_vocab or 0, out_path))
