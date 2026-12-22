-- lexicon.lua: Low-RAM binary-search lookup over sorted UTF-8 gloss_compact.tsv
-- Format per line: form\tlemma\trank\tdisplay
-- Designed for 512MB RAM Kindle 10th gen: keeps almost zero memory footprint.

local Lexicon = {}
Lexicon.__index = Lexicon

function Lexicon.open(path)
    local f, err = io.open(path, "rb")
    if not f then
        return nil, err
    end
    local size = f:seek("end")
    return setmetatable({
        file = f,
        size = size or 0,
        cache = {},
    }, Lexicon)
end

function Lexicon:close()
    if self.file then
        self.file:close()
        self.file = nil
    end
    self.cache = {}
end

local function parse_line(line)
    if not line or line == "" then return nil end
    line = line:gsub("\r$", "")
    local form, lemma, rank_s, display = line:match("^([^\t]+)\t([^\t]+)\t(%d+)\t(.+)$")
    if not form then return nil end
    return {
        form = form,
        lemma = lemma,
        rank = tonumber(rank_s) or 99999,
        display = display,
    }
end

function Lexicon:lookup_exact(word)
    if not self.file or self.size == 0 or not word or word == "" then
        return nil
    end
    local cached = self.cache[word]
    if cached ~= nil then
        return cached ~= false and cached or nil
    end

    local lo, hi = 0, self.size
    local f = self.file
    local found = nil

    while lo < hi do
        local mid = math.floor((lo + hi) / 2)
        f:seek("set", mid)
        if mid > 0 then
            f:read("*l") -- skip partial line
        end
        local pos = f:seek()
        if not pos or pos >= hi then
            -- Fallback linear scan from lo
            f:seek("set", lo)
            if lo > 0 then f:read("*l") end
            while true do
                local p2 = f:seek()
                if not p2 or p2 >= hi then break end
                local l = f:read("*l")
                if not l then break end
                local entry = parse_line(l)
                if entry then
                    if entry.form == word then
                        found = entry
                        break
                    elseif entry.form > word then
                        break
                    end
                end
            end
            break
        end

        local line = f:read("*l")
        if not line then break end
        local entry = parse_line(line)
        if not entry then break end

        if entry.form == word then
            found = entry
            break
        elseif entry.form < word then
            lo = f:seek() or hi
        else
            hi = mid
        end
    end

    -- Also check offset 0 edge case if lo == 0 and not found
    if not found and lo == 0 then
        f:seek("set", 0)
        local line = f:read("*l")
        local entry = parse_line(line)
        if entry and entry.form == word then
            found = entry
        end
    end

    self.cache[word] = found or false
    return found
end

-- German UTF-8 lowercase helper (covers Ä, Ö, Ü and ASCII A-Z)
local function de_lower(s)
    s = s:lower()
    s = s:gsub("Ä", "ä"):gsub("Ö", "ö"):gsub("Ü", "ü")
    return s
end

function Lexicon:lookup(word)
    local res = self:lookup_exact(word)
    if res then return res end
    local low = de_lower(word)
    if low ~= word then
        return self:lookup_exact(low)
    end
    return nil
end

return Lexicon
