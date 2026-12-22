-- main.lua: KOReader plugin "Deutsch lernen — Báo tiếng Đức hằng ngày có chú thích"

local ConfirmBox = require("ui/widget/confirmbox")
local DataStorage = require("datastorage")
local Dispatcher = require("dispatcher")
local InfoMessage = require("ui/widget/infomessage")
local NetworkMgr = require("ui/network/manager")
local UIManager = require("ui/uimanager")
local WidgetContainer = require("ui/widget/container/widgetcontainer")
local lfs = require("libs/libkoreader-lfs")
local logger = require("logger")
local _ = require("gettext")

local plugin_dir = (debug.getinfo(1, "S").source or ""):match("@?(.*/)")
if plugin_dir then
    package.path = plugin_dir .. "?.lua;" .. package.path
end

local Lexicon = require("lexicon")
local Sources = require("sources")
local Builder = require("newspaper_builder")

local DeutschLernen = WidgetContainer:extend{
    name = "deutschlernen",
    is_doc_only = false,
}

local DEFAULT_SETTINGS = {
    threshold = 1500, -- A2 default (A1=800, A2=1500, B1=3000, B2=6000)
    per_source = 4,
    keep_days = 14,
    src_nachrichtenleicht = true,
    src_dw_lgn = true,
    src_tagesschau = true,
    output_dir = "/mnt/us/documents/Deutsch/3_Zeitung",
}

function DeutschLernen:init()
    self.settings = G_reader_settings:readSetting("deutschlernen") or {}
    for k, v in pairs(DEFAULT_SETTINGS) do
        if self.settings[k] == nil then
            self.settings[k] = v
        end
    end
    self.ui.menu:registerToMainMenu(self)
    Dispatcher:registerAction("deutschlernen_download", {
        category = "none",
        event = "DeutschLernenDownload",
        title = _("Deutsch lernen: Tải báo hôm nay"),
        general = true,
    })
end

function DeutschLernen:saveSettings()
    G_reader_settings:saveSetting("deutschlernen", self.settings)
end

function DeutschLernen:getOutputDir()
    local dir = self.settings.output_dir
    -- Fallback when running in emulator (not on Kindle /mnt/us)
    if lfs.attributes("/mnt/us", "mode") ~= "directory" then
        dir = DataStorage:getDataDir() .. "/Deutsch_Zeitung"
    end
    os.execute('mkdir -p "' .. dir .. '"')
    return dir
end

local function http_get(url, depth)
    depth = depth or 0
    if depth > 5 then return nil end
    local ltn12 = require("ltn12")
    local socketutil = require("socketutil")
    local http_mod
    if url:match("^https://") then
        http_mod = require("ssl.https")
    else
        http_mod = require("socket.http")
    end
    socketutil:set_timeout(15, 30)
    local chunks = {}
    local ok, code, headers = http_mod.request{
        url = url,
        sink = ltn12.sink.table(chunks),
        headers = { ["User-Agent"] = "KOReader-DeutschLernen/1.0" },
    }
    socketutil:reset_timeout()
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
    logger.warn("DeutschLernen HTTP failed:", url, code)
    return nil
end

function DeutschLernen:pruneOldFiles(dir)
    local keep = self.settings.keep_days or 14
    local files = {}
    for fname in lfs.dir(dir) do
        if fname:match("^%d%d%d%d%-%d%d%-%d%d_Zeitung%.epub$") then
            table.insert(files, fname)
        end
    end
    table.sort(files)
    while #files > keep do
        local oldest = table.remove(files, 1)
        os.remove(dir .. "/" .. oldest)
    end
end

function DeutschLernen:getLatestFile()
    local dir = self:getOutputDir()
    local files = {}
    for fname in lfs.dir(dir) do
        if fname:match("_Zeitung%.epub$") then
            table.insert(files, fname)
        end
    end
    table.sort(files)
    if #files > 0 then
        return dir .. "/" .. files[#files]
    end
    return nil
end

function DeutschLernen:onDeutschLernenDownload()
    NetworkMgr:runWhenOnline(function()
        self:downloadToday()
    end)
end

function DeutschLernen:downloadToday()
    local msg = InfoMessage:new{
        text = _("Đang tải báo tiếng Đức (A2/B1/B2) và tạo chú thích từ vựng...\nVui lòng đợi khoảng 15–30 giây."),
        timeout = 1,
    }
    UIManager:show(msg)
    UIManager:forceRePaint()

    local articles = {}
    local limit = self.settings.per_source or 4

    local function safe_fetch(fn, lim)
        local ok, res = pcall(fn, http_get, lim)
        if ok and type(res) == "table" then
            for _, a in ipairs(res) do
                table.insert(articles, a)
            end
        else
            logger.warn("DeutschLernen source error:", res)
        end
    end

    if self.settings.src_nachrichtenleicht then
        safe_fetch(Sources.fetch_nachrichtenleicht, limit)
    end
    if self.settings.src_dw_lgn then
        safe_fetch(Sources.fetch_dw_lgn, math.min(limit, 2))
    end
    if self.settings.src_tagesschau then
        safe_fetch(Sources.fetch_tagesschau, limit)
    end

    if #articles == 0 then
        UIManager:show(InfoMessage:new{
            text = _("Không tải được bài báo nào. Hãy kiểm tra lại kết nối WiFi rồi thử lại."),
        })
        return
    end

    local base_dir = self.path and (self.path .. "/") or plugin_dir or "/mnt/us/koreader/plugins/deutschlernen.koplugin/"
    local lex_path = base_dir .. "data/gloss_compact.tsv"
    local lex = Lexicon.open(lex_path)

    local dir = self:getOutputDir()
    local date_str = os.date("%Y-%m-%d")
    local out_path = dir .. "/" .. date_str .. "_Zeitung.epub"

    local ok_build, total_vocab = Builder.build_epub(out_path, articles, lex, self.settings.threshold, date_str)
    if lex then lex:close() end

    if not ok_build then
        UIManager:show(InfoMessage:new{
            text = _("Lỗi khi tạo file EPUB báo tiếng Đức."),
        })
        return
    end

    self:pruneOldFiles(dir)

    UIManager:show(ConfirmBox:new{
        text = string.format(
            _("Đã tạo xong báo hôm nay (%s)!\n• %d bài báo (A2/B1/B2)\n• %d từ vựng đã gắn chú thích popup\n\nMở đọc ngay bây giờ?"),
            date_str, #articles, total_vocab or 0
        ),
        ok_text = _("Đọc ngay"),
        cancel_text = _("Để sau"),
        ok_callback = function()
            local ReaderUI = require("apps/reader/readerui")
            ReaderUI:showReader(out_path)
        end,
    })
end

function DeutschLernen:addToMainMenu(menu_items)
    local function level_item(label, val)
        return {
            text = label,
            checked_func = function() return self.settings.threshold == val end,
            callback = function()
                self.settings.threshold = val
                self:saveSettings()
            end,
        }
    end

    menu_items.deutschlernen = {
        text = _("Deutsch lernen (Báo tiếng Đức)"),
        sorting_hint = "more_tools",
        sub_item_table = {
            {
                text = _("Tải báo hôm nay (Zeitung herunterladen)"),
                callback = function()
                    self:onDeutschLernenDownload()
                end,
            },
            {
                text = _("Mở báo mới nhất"),
                callback = function()
                    local latest = self:getLatestFile()
                    if latest then
                        local ReaderUI = require("apps/reader/readerui")
                        ReaderUI:showReader(latest)
                    else
                        UIManager:show(InfoMessage:new{
                            text = _("Chưa có số báo nào. Hãy chọn 'Tải báo hôm nay' trước!"),
                        })
                    end
                end,
            },
            {
                text = _("Trình độ chú thích từ vựng"),
                sub_item_table = {
                    level_item(_("A1 — Chú thích nhiều (rank > 800)"), 800),
                    level_item(_("A2 — Khuyên dùng cho bạn (rank > 1500)"), 1500),
                    level_item(_("B1 — Trung cấp (rank > 3000)"), 3000),
                    level_item(_("B2 — Nâng cao (rank > 6000)"), 6000),
                },
            },
            {
                text = _("Nguồn tin"),
                sub_item_table = {
                    {
                        text = _("A2 · Nachrichtenleicht (Einfache Sprache)"),
                        checked_func = function() return self.settings.src_nachrichtenleicht end,
                        callback = function()
                            self.settings.src_nachrichtenleicht = not self.settings.src_nachrichtenleicht
                            self:saveSettings()
                        end,
                    },
                    {
                        text = _("B1 · DW Langsam Gesprochene Nachrichten"),
                        checked_func = function() return self.settings.src_dw_lgn end,
                        callback = function()
                            self.settings.src_dw_lgn = not self.settings.src_dw_lgn
                            self:saveSettings()
                        end,
                    },
                    {
                        text = _("B2 · tagesschau.de (Tin tức chính thống)"),
                        checked_func = function() return self.settings.src_tagesschau end,
                        callback = function()
                            self.settings.src_tagesschau = not self.settings.src_tagesschau
                            self:saveSettings()
                        end,
                    },
                },
            },
            {
                text = _("Số bài mỗi nguồn"),
                sub_item_table = {
                    { text = "3 bài", checked_func = function() return self.settings.per_source == 3 end, callback = function() self.settings.per_source = 3; self:saveSettings() end },
                    { text = "4 bài (mặc định)", checked_func = function() return self.settings.per_source == 4 end, callback = function() self.settings.per_source = 4; self:saveSettings() end },
                    { text = "6 bài", checked_func = function() return self.settings.per_source == 6 end, callback = function() self.settings.per_source = 6; self:saveSettings() end },
                },
            },
            {
                text = _("Giới thiệu"),
                callback = function()
                    UIManager:show(InfoMessage:new{
                        text = _("Deutsch lernen cho KOReader\n\nTự động tải báo tiếng Đức phân cấp A2/B1/B2 qua WiFi và gắn chú thích từ vựng Việt–Anh dạng popup.\n\nFile báo lưu tại:\n/mnt/us/documents/Deutsch/3_Zeitung/"),
                    })
                end,
            },
        },
    }
end

return DeutschLernen
