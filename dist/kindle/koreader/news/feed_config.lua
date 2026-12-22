return {
-- Cấu hình nguồn tin tiếng Đức cho plugin News Downloader có sẵn trong KOReader.
-- Đặt file này tại: /mnt/us/koreader/news/feed_config.lua
-- Sử dụng trong KOReader: Menu trên cùng -> Biểu tượng cờ lê (Tools) -> News downloader -> Download news
--
-- Mẹo: Để đọc báo CÓ CHÚ THÍCH TỪ VỰNG TỰ ĐỘNG (Việt + Anh), hãy dùng plugin "Deutsch lernen"
-- (Tools -> Deutsch lernen -> Tải báo hôm nay).

    -- =========================================================================
    -- TRÌNH ĐỘ A2: LEICHTE / EINFACHE SPRACHE (Tiếng Đức dễ hiểu)
    -- =========================================================================
    {
        "https://www.ndr.de/fernsehen/barrierefreie_angebote/leichte_sprache/index-rss.xml",
        limit = 5,
        download_full_article = true,
        include_images = false,
        enable_filter = true,
        filter_element = "article",
        block_element = "",
        max_age = "5d",
    },

    -- =========================================================================
    -- TRÌNH ĐỘ B1: DEUTSCHE WELLE — DEUTSCH LERNEN
    -- =========================================================================
    {
        "https://rss.dw.com/xml/DKpodcast_lgn_de",
        limit = 3,
        download_full_article = true,
        include_images = false,
        enable_filter = true,
        filter_element = "main",
        block_element = "nav",
        max_age = "5d",
    },
    {
        "https://rss.dw.com/xml/DKpodcast_alltagsdeutsch_de",
        limit = 2,
        download_full_article = true,
        include_images = false,
        enable_filter = true,
        filter_element = "main",
        block_element = "nav",
        max_age = "14d",
    },

    -- =========================================================================
    -- TRÌNH ĐỘ B2: TIN TỨC ĐỨC CHÍNH THỐNG (Tagesschau, Deutschlandfunk, DW)
    -- =========================================================================
    {
        "https://www.tagesschau.de/xml/rss2/",
        limit = 6,
        download_full_article = true,
        include_images = false,
        enable_filter = true,
        filter_element = "article",
        block_element = "",
        max_age = "2d",
    },
    {
        "https://www.deutschlandfunk.de/nachrichten-100.rss",
        limit = 6,
        download_full_article = false,
        include_images = false,
        enable_filter = false,
        filter_element = "",
        block_element = "",
        max_age = "2d",
    },
    {
        "https://rss.dw.com/rdf/rss-de-all",
        limit = 5,
        download_full_article = true,
        include_images = false,
        enable_filter = true,
        filter_element = "article",
        block_element = "",
        max_age = "2d",
    },

    -- =========================================================================
    -- TRÌNH ĐỘ B2+ / MỞ RỘNG (Bỏ dấu "--" ở đầu dòng khi bạn muốn bật thêm)
    -- =========================================================================
    -- { "https://newsfeed.zeit.de/index", limit = 4, download_full_article = true, include_images = false, enable_filter = true, filter_element = "article", block_element = "", max_age = "2d" },
    -- { "https://www.spiegel.de/schlagzeilen/tops/index.rss", limit = 4, download_full_article = true, include_images = false, enable_filter = true, filter_element = "article", block_element = "", max_age = "2d" },
    -- { "https://www.spektrum.de/alias/rss/spektrum-de-rss-feed/996406", limit = 3, download_full_article = true, include_images = false, enable_filter = true, filter_element = "article", block_element = "", max_age = "5d" },

}--do NOT change this line
