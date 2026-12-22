-- sources.lua: Modular German news fetchers (A2 Nachrichtenleicht, B1 DW LGN, B2 Tagesschau)
-- Each fetcher takes (http_get, limit) and returns list of articles:
-- { title=..., source=..., level=..., date=..., url=..., paragraphs={...} }

local ok_json, json = pcall(require, "rapidjson")
if not ok_json then
    ok_json, json = pcall(require, "cjson")
end
if not ok_json then
    ok_json, json = pcall(require, "json")
end

local Sources = {}

local function decode_entities(s)
    if not s then return "" end
    local map = {
        amp = "&", lt = "<", gt = ">", quot = '"', apos = "'",
        nbsp = " ", ndash = "–", mdash = "—", hellip = "…",
        laquo = "«", raquo = "»", bdquo = "„", ldquo = "“",
        auml = "ä", ouml = "ö", uuml = "ü",
        Auml = "Ä", Ouml = "Ö", Uuml = "Ü", szlig = "ß",
        euro = "€",
    }
    s = s:gsub("&([a-zA-Z]+);", function(k) return map[k] or ("&" .. k .. ";") end)
    s = s:gsub("&#(%d+);", function(n)
        local code = tonumber(n)
        if not code then return "" end
        if code < 128 then return string.char(code) end
        if code < 2048 then
            return string.char(192 + math.floor(code / 64), 128 + (code % 64))
        end
        if code < 65536 then
            return string.char(
                224 + math.floor(code / 4096),
                128 + (math.floor(code / 64) % 64),
                128 + (code % 64)
            )
        end
        return ""
    end)
    return s
end

local function strip_html(s)
    if not s then return "" end
    s = s:gsub("<script[^>]*>.-</script>", " ")
    s = s:gsub("<style[^>]*>.-</style>", " ")
    s = s:gsub("<br%s*/?>", "\n")
    s = s:gsub("<[^>]+>", " ")
    s = decode_entities(s)
    s = s:gsub("[ \t\r]+", " ")
    s = s:gsub("\n+", "\n")
    return s:match("^%s*(.-)%s*$") or ""
end

-- ============================================================================
-- 1. A2 · Nachrichtenleicht (Deutschlandfunk — Einfache Sprache)
-- ============================================================================
local NL_SKIP = {
    ["benutzung-100.html"] = true,
    ["erklaerung-100.html"] = true,
    ["podcast-100.html"] = true,
    ["impressum-100.html"] = true,
    ["datenschutz-100.html"] = true,
    ["kontakt-100.html"] = true,
    ["ueber-uns-100.html"] = true,
    ["woerterbuch-100.html"] = true,
    ["leichte-sprache-100.html"] = true,
}

function Sources.fetch_nachrichtenleicht(http_get, limit)
    limit = limit or 4
    local articles = {}
    local html = http_get("https://www.nachrichtenleicht.de/")
    if not html or #html < 500 then return articles end

    local seen = {}
    local links = {}
    for url in html:gmatch("https://www%.nachrichtenleicht%.de/([a-z0-9%-]+%-100%.html)") do
        if not NL_SKIP[url] and not seen[url] then
            seen[url] = true
            table.insert(links, "https://www.nachrichtenleicht.de/" .. url)
            if #links >= limit + 4 then break end
        end
    end

    for _, url in ipairs(links) do
        if #articles >= limit then break end
        local page = http_get(url)
        if page and #page > 500 then
            local title = page:match("<title>(.-)</title>")
                or page:match("<h1[^>]*>(.-)</h1>") or "Nachrichtenleicht"
            title = strip_html(title):gsub("%s*|%s*Nachrichtenleicht.*$", ""):gsub("%s*-%s*Nachrichtenleicht.*$", "")

            local paras = {}
            -- Extract article-details-text blocks
            for block in page:gmatch('class="[^"]*article%-details%-text[^"]*"[^>]*>(.-)</div>') do
                local txt = strip_html(block)
                if #txt > 35 then
                    table.insert(paras, txt)
                end
            end
            if #paras > 0 then
                table.insert(articles, {
                    title = title,
                    source = "Nachrichtenleicht (DLF)",
                    level = "A2 · Einfache Sprache",
                    date = os.date("%Y-%m-%d"),
                    url = url,
                    paragraphs = paras,
                })
            end
        end
    end
    return articles
end

-- ============================================================================
-- 2. B1 · Deutsche Welle — Langsam Gesprochene Nachrichten (RSS + Transcript)
-- ============================================================================
function Sources.fetch_dw_lgn(http_get, limit)
    limit = limit or 2
    local articles = {}
    local rss = http_get("https://rss.dw.com/xml/DKpodcast_lgn_de")
    if not rss or #rss < 200 then return articles end

    for item in rss:gmatch("<item>(.-)</item>") do
        if #articles >= limit then break end
        local title = item:match("<title>(.-)</title>") or "DW Nachrichten"
        title = title:gsub("^<!%[CDATA%[", ""):gsub("%]%]$", "")
        title = strip_html(title)

        local link = item:match("<link>(.-)</link>") or ""
        link = link:gsub("^%s+", ""):gsub("%s+$", "")
        local pub = item:match("<pubDate>(.-)</pubDate>") or os.date("%Y-%m-%d")
        local clean_url = link:gsub("%?.*$", "")

        local paras = {}
        if clean_url ~= "" then
            local page = http_get(clean_url)
            if page and #page > 1000 then
                for p in page:gmatch("<p[^>]*>(.-)</p>") do
                    local txt = strip_html(p)
                    -- Filter out navigation/cookie/audio fallback noise
                    if #txt > 65
                        and not txt:find("Toggle navigation", 1, true)
                        and not txt:find("Cookie", 1, true)
                        and not txt:find("Datenschutz", 1, true)
                    then
                        txt = txt:gsub("^Dein Browser unterstützt das audio%-Element nicht%.%s*", "")
                        if #txt > 50 then
                            table.insert(paras, txt)
                        end
                    end
                end
            end
        end

        if #paras > 0 then
            table.insert(articles, {
                title = title,
                source = "DW Langsam Gesprochene Nachrichten",
                level = "B1 · DW Deutsch lernen",
                date = pub:sub(1, 16),
                url = clean_url,
                paragraphs = paras,
            })
        end
    end
    return articles
end

-- ============================================================================
-- 3. B2 · tagesschau.de (Official JSON API — Inland & Ausland)
-- ============================================================================
function Sources.fetch_tagesschau(http_get, limit)
    limit = limit or 5
    local articles = {}
    if not ok_json or not json then return articles end

    local raw = http_get("https://www.tagesschau.de/api2u/news/?ressort=inland")
    if not raw or #raw < 100 then return articles end

    local ok, data = pcall(json.decode, raw)
    if not ok or type(data) ~= "table" or type(data.news) ~= "table" then
        return articles
    end

    for _, item in ipairs(data.news) do
        if #articles >= limit then break end
        if type(item) == "table" and item.details and item.type == "story" then
            local det_raw = http_get(item.details)
            if det_raw and #det_raw > 100 then
                local ok2, det = pcall(json.decode, det_raw)
                if ok2 and type(det) == "table" and type(det.content) == "table" then
                    local paras = {}
                    for _, block in ipairs(det.content) do
                        if type(block) == "table" and (block.type == "text" or block.type == "headline") and block.value then
                            local txt = strip_html(block.value)
                            if #txt > 20 then
                                table.insert(paras, txt)
                            end
                        end
                    end
                    if #paras > 0 then
                        table.insert(articles, {
                            title = strip_html(item.title or "tagesschau"),
                            source = "tagesschau.de",
                            level = "B2 · Aktuelle Nachrichten",
                            date = (item.date or os.date("%Y-%m-%d")):sub(1, 10),
                            url = item.shareURL or item.detailsweb or "",
                            paragraphs = paras,
                        })
                    end
                end
            end
        end
    end
    return articles
end

return Sources
