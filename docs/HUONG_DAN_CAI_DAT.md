# Hướng dẫn biến Kindle 10th Gen (KOReader) thành máy học tiếng Đức A2 → B2

Hệ thống **Kindle-Deutsch** được thiết kế riêng cho **Kindle 10th Generation (màn hình e-ink 6 inch 600×800, 512 MB RAM, WiFi)** chạy **KOReader**, tối ưu cho người Việt ở trình độ **giữa A2** hướng tới **B2** với giải thích **song ngữ Việt – Anh**.

---

## 1. Hệ thống này bao gồm những gì?

1. **Bộ 3 từ điển StarDict ngoại tuyến** (`koreader/data/dict/`):
   - **Deutsch-Việt Lernwörterbuch** (tự biên soạn riêng cho bạn): ~82.000 mục từ + ~375.000 dạng biến thể (chạm `ging` → ra `gehen`, chạm `Häuser` → ra `das ▲ Haus`), hiển thị rõ giống **der ■ / die ● / das ▲**, số nhiều, Genitiv, 3 dạng động từ + `haben/sein`, dấu tách động từ (`an|kommen`), giới từ + cách (`+Akk/+Dat/+Gen`), cấp độ `A1–C2`, nghĩa **Tiếng Việt + English**.
   - **German-English Wiktionary** (Vuizur): tra cứu sâu bằng tiếng Anh khi cần nhiều sắc thái nghĩa.
   - **Deutsch-Wiktionary-Monolingual** (`de-de`): từ điển đơn ngữ Đức–Đức để chuyển sang dùng khi lên B2.

2. **Plugin KOReader `deutschlernen.koplugin` — Báo tiếng Đức hằng ngày CÓ CHÚ THÍCH tự động ngay trên Kindle**:
   - Chạy trực tiếp trên Kindle qua WiFi — **không cần máy tính**!
   - Tự động tải 3 nguồn tin phân cấp:
     - **A2 · Nachrichtenleicht (Deutschlandfunk)**: tin tức tiếng Đức dễ hiểu (*Einfache Sprache*).
     - **B1 · DW Langsam Gesprochene Nachrichten**: bản tin luyện nghe/đọc kinh điển của Deutsche Welle.
     - **B2 · tagesschau.de**: tin tức thời sự Đức chính thống qua API chính thức.
   - Tự động tra kho từ vựng tối ưu bộ nhớ (binary search trực tiếp trên đĩa, gần như 0 MB RAM) và tạo file **EPUB3 có chú thích popup Việt–Anh** + bảng **Wortschatz** cuối mỗi bài, lưu vào `/mnt/us/documents/Deutsch/3_Zeitung/YYYY-MM-DD_Zeitung.epub`.
   - Kèm thêm cấu hình **News Downloader** (`koreader/news/feed_config.lua`) với các nguồn RSS tiếng Đức đã kiểm thử sẵn.

3. **6 Tác phẩm kinh điển tiếng Đức có chú thích NLP (A2 → B2)** (`documents/Deutsch/1_Bücher/`):
   - `01_A2_Grimm_Maerchen.epub` — 8 truyện cổ tích chọn lọc của anh em nhà Grimm
   - `02_A2-B1_Hebel_Kalendergeschichten.epub` — 6 truyện ngắn hóm hỉnh kinh điển (*Kannitverstan, Unverhofftes Wiedersehen...*)
   - `03_B1_Storm_Immensee.epub` — Theodor Storm, *Immensee*
   - `04_B1-B2_Kafka_Die_Verwandlung.epub` — Franz Kafka, *Die Verwandlung* (Hóa thân)
   - `05_B2_Hoffmann_Der_Sandmann.epub` — E.T.A. Hoffmann, *Der Sandmann*
   - `06_B2_Marc_Aurel_Selbstbetrachtungen.epub` — Marcus Aurelius, *Selbstbetrachtungen* (Meditations — 12 quyển Suy tưởng Khắc kỷ)
   - Mỗi chương đều có: giới thiệu tiếng Việt, **Wortschatz trước khi đọc**, **popup chú thích từ vựng & ngữ pháp tiếng Việt** (Präteritum bất quy tắc, Konjunktiv I/II, động từ tách được, mệnh đề phụ Nebensatz), bảng **Wortschatz** và hộp **Grammatik im Kapitel** cuối chương.

4. **Bộ 3 sách Ngữ pháp & Lộ trình A2 → B2 bằng tiếng Việt** (`documents/Deutsch/2_Grammatik/`):
   - `01_Ngu_Phap_Tieng_Duc_A2_B1.epub`
   - `02_Ngu_Phap_Tieng_Duc_B1_B2.epub`
   - `03_Lo_Trinh_A2_B2_Va_Huong_Dan_Kindle.epub`

5. **AI Gia sư tiếng Đức ngay trên Kindle** (`koreader/plugins/assistant.koplugin/`):
   - Đã cài sẵn 5 nút bấm tiếng Việt: **Từ vựng DE (Việt+Anh)**, **Ngữ pháp DE (A2→B2)**, **Dịch Việt + Cụm hay**, **Đơn giản hóa (A2)**, **Tạo Flashcard**.
   - Cấu hình mặc định dùng **Gemini 2.5 Flash** (có gói API miễn phí từ Google AI Studio).

6. **60 Thẻ màn hình chờ học tiếng Đức** (`koreader/screensaver-deutsch/`):
   - Ảnh 600×800 đen trắng độ tương phản cao dành riêng cho Kindle 10th gen (30 thẻ ngữ pháp + 30 thẻ từ vựng B1–B2). Mỗi lần tắt máy là một lần ôn bài!

---

## 2. Cách cài đặt từ máy tính Ubuntu (1 lệnh duy nhất)

1. Cắm Kindle 10th Gen vào máy Ubuntu bằng cáp USB.
2. Mở Terminal tại thư mục `kindle-deutsch` và chạy:

```bash
chmod +x install.sh
./install.sh
```

*(Hoặc chỉ định rõ thư mục gắn Kindle: `./install.sh /media/$USER/Kindle`)*

3. Trong lúc chạy, script sẽ hỏi bạn có muốn nhập **Gemini API Key** (miễn phí tại `https://aistudio.google.com/apikey`) để kích hoạt AI Gia sư không — bạn có thể dán vào ngay hoặc nhấn Enter để cài sau.
4. Ngắt kết nối (Eject) Kindle an toàn rồi mở (hoặc khởi động lại) **KOReader**.

---

## 3. Thiết lập 4 bước trong KOReader (chỉ làm 1 lần)

1. **Bật popup chú thích**:
   Mở một cuốn sách bất kỳ → Chạm mép trên → biểu tượng **Bánh răng** → *Document* → bật **Show footnotes in popup**.
2. **Sắp xếp thứ tự từ điển**:
   Menu trên → **Kính lúp** → *Dictionary settings* → *Manage dictionaries* → kéo **Deutsch-Việt Lernwörterbuch** lên vị trí #1, **German-English Wiktionary** #2, **Deutsch-Wiktionary** #3.
3. **Bật màn hình chờ Flashcard tiếng Đức**:
   Menu trên → **Bánh răng** → *Screen* → *Sleep screen* → *Wallpaper* → chọn **Show random image from folder** → trỏ tới `/mnt/us/koreader/screensaver-deutsch`.
4. **Thử tải báo tiếng Đức hôm nay**:
   Bật WiFi → Menu trên → **Cờ lê (Tools)** → *More tools* → **Deutsch lernen (Báo tiếng Đức)** → **Tải báo hôm nay**.
   *(Mẹo: Bạn có thể gán hành động `Deutsch lernen: Tải báo hôm nay` vào cử chỉ vuốt trong Bánh răng → Taps and gestures → Gesture manager!)*
