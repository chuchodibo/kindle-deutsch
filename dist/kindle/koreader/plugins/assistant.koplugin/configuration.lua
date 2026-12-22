-- Cấu hình AI Assistant tối ưu cho việc học tiếng Đức (A2 -> B2, giải thích Tiếng Việt + English)
-- Hướng dẫn: Thay "YOUR_GEMINI_API_KEY" bằng API key miễn phí từ https://aistudio.google.com/apikey
-- (hoặc đổi default = true sang provider khác như OpenAI / DeepSeek / OpenRouter).

local CONFIGURATION = {
    provider_settings = {
        gemini = {
            default = true,
            visible = true,
            display_name = "Gemini (Khuyên dùng - có gói miễn phí)",
            model = "gemini-2.5-flash",
            base_url = "https://generativelanguage.googleapis.com/v1beta/models/",
            api_key = "YOUR_GEMINI_API_KEY",
        },
        openai = {
            visible = true,
            display_name = "OpenAI",
            model = "gpt-4o-mini",
            base_url = "https://api.openai.com/v1",
            api_key = "YOUR_OPENAI_API_KEY",
        },
        openai_deepseek = {
            visible = true,
            display_name = "DeepSeek",
            model = "deepseek-chat",
            base_url = "https://api.deepseek.com/v1",
            api_key = "YOUR_DEEPSEEK_API_KEY",
        },
        openai_openrouter = {
            visible = true,
            display_name = "OpenRouter",
            model = "openrouter/free",
            base_url = "https://openrouter.ai/api/v1",
            api_key = "YOUR_OPENROUTER_API_KEY",
        },
    },

    features = {
        system_prompt = "Bạn là gia sư tiếng Đức chuyên dạy học viên người Việt ở trình độ A2 đang hướng tới B2. Luôn trả lời ngắn gọn, rõ ràng, dễ đọc trên màn hình e-ink 6 inch (không dùng bảng phức tạp). Giải thích bằng tiếng Việt kèm nghĩa tiếng Anh ngắn gọn.",
        updater_disabled = false,
        default_folder_for_logs = "/mnt/us/documents/Deutsch/AI_Notes/",

        prompts = {
            -- Ẩn một số nút mặc định ít dùng để popup gọn trên màn hình 6 inch
            identify_book      = { visible = false },
            historical_context = { visible = false },
            wikipedia          = { visible = false },

            -- 1. Giải thích từ vựng tiếng Đức sâu theo ngữ cảnh (hiện cả trên popup từ điển)
            de_vocab = {
                text = "Từ vựng DE (Việt+Anh)",
                order = 1,
                show_on_main_popup = true,
                show_on_dictionary_popup = true,
                use_book_context = false,
                show_suggestions = false,
                system_prompt = "Bạn là từ điển học thuật Đức–Việt–Anh dành cho người học trình độ A2–B2. Trả lời cực kỳ súc tích, rõ ràng cho màn hình e-ink.",
                user_prompt = [[Giải thích từ/cụm từ tiếng Đức sau trong ngữ cảnh:
"{highlight}"

Trả lời theo đúng mẫu ngắn gọn:
- **Từ gốc**: (nếu là danh từ: ghi rõ der/die/das + số nhiều; nếu là động từ: ghi Infinitiv · Präteritum · Partizip II + haben/sein, đánh dấu động từ tách nếu có, ví dụ an|kommen; nếu có giới từ đi kèm: ghi rõ +Akk/+Dat/+Gen).
- **Nghĩa**: Tiếng Việt (in đậm) · English.
- **Ngữ cảnh**: 1 câu giải thích sắc thái trong đoạn này.
- **Ví dụ (A2–B1)**: 1 câu ví dụ tiếng Đức + dịch tiếng Việt.]],
            },

            -- 2. Phân tích ngữ pháp tiếng Đức
            de_grammar = {
                text = "Ngữ pháp DE (A2→B2)",
                order = 2,
                show_on_main_popup = true,
                show_on_dictionary_popup = true,
                use_book_context = false,
                show_suggestions = false,
                system_prompt = "Bạn là giáo viên ngữ pháp tiếng Đức cho người Việt (trình độ A2 lên B2). Giải thích súc tích, dùng thuật ngữ tiếng Đức kèm tiếng Việt.",
                user_prompt = [[Phân tích ngữ pháp đoạn tiếng Đức sau:
"{highlight}"

Trả lời ngắn gọn:
1. **Dịch nghĩa**: Tiếng Việt tự nhiên (kèm tiếng Anh nếu hữu ích).
2. **Cấu trúc câu**: Chỉ rõ động từ chính (V2 / cuối câu trong Nebensatz / Satzklammer), chủ ngữ (Nominativ), tân ngữ (Akkusativ/Dativ/Genitiv).
3. **Điểm ngữ pháp đáng chú ý**: Thì (Präteritum/Perfekt/Passiv/Konjunktiv), động từ tách, liên từ, cụm cố định (nếu có).
4. **Mẹo nhớ (A2→B2)**: 1 câu tóm tắt ngắn để áp dụng sau này.]],
            },

            -- 3. Dịch sang tiếng Việt tự nhiên + đối chiếu cấu trúc
            de_translate = {
                text = "Dịch Việt + Cụm hay",
                order = 3,
                show_on_main_popup = true,
                use_book_context = false,
                show_suggestions = false,
                system_prompt = "Bạn là dịch giả Đức–Việt. Dịch tự nhiên, chính xác, gọn gàng cho màn hình e-ink.",
                user_prompt = [[Dịch đoạn tiếng Đức sau sang tiếng Việt tự nhiên:
"{highlight}"

Sau bản dịch, liệt kê tối đa 3 cụm từ/thành ngữ hay trong đoạn theo dạng:
- **Cụm tiếng Đức** = nghĩa tiếng Việt · English]],
            },

            -- 4. Viết lại bằng tiếng Đức dễ hơn (A2) để luyện đọc
            de_simplify = {
                text = "Đơn giản hóa (A2)",
                order = 4,
                show_on_main_popup = true,
                use_book_context = false,
                show_suggestions = false,
                system_prompt = "Bạn là biên tập viên Einfache Sprache (tiếng Đức dễ hiểu trình độ A2).",
                user_prompt = [[Viết lại đoạn tiếng Đức sau bằng tiếng Đức đơn giản trình độ A2 (câu ngắn, từ phổ thông), sau đó dịch ngắn sang tiếng Việt:
"{highlight}"]],
            },

            -- 5. Tạo thẻ ôn tập (Flashcard)
            de_flashcard = {
                text = "Tạo Flashcard",
                order = 5,
                show_on_main_popup = true,
                use_book_context = false,
                show_suggestions = false,
                system_prompt = "Bạn tạo thẻ học từ vựng tiếng Đức ngắn gọn theo phương pháp Cloze.",
                user_prompt = [[Từ đoạn "{highlight}", tạo 1–2 thẻ ôn tập tiếng Đức:
- **Mặt trước**: Câu tiếng Đức có chỗ trống `___` (kèm gợi ý nghĩa tiếng Việt trong ngoặc).
- **Mặt sau**: Từ đúng + dạng gốc (der/die/das hoặc 3 dạng động từ) + nghĩa Việt · Anh.]],
            },
        },
    },
}

return CONFIGURATION
