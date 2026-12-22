# Kindle-Deutsch (Kindle 10th Gen + KOReader)

Hệ thống học tiếng Đức toàn diện từ **A2 → B2** (giải thích **Tiếng Việt + English**) dành cho **Kindle 10th Generation đã jailbreak cài KOReader**.

## Tính năng chính
- **3 Từ điển StarDict ngoại tuyến**: *Deutsch-Việt Lernwörterbuch* (81.966 mục từ + 375.130 dạng biến thể, giống `der ■ / die ● / das ▲`, 3 dạng động từ, giới từ + cách), *Vuizur German-English*, và *Wiktionary Đức–Đức*.
- **Plugin `deutschlernen.koplugin`**: Tự tải báo tiếng Đức hằng ngày qua WiFi ngay trên Kindle (A2 Nachrichtenleicht, B1 DW Langsam Gesprochene Nachrichten, B2 tagesschau.de) và gắn popup chú thích Việt–Anh tự động.
- **6 Tác phẩm kinh điển có chú thích NLP (A2 → B2)**: Grimms Märchen, Hebel *Kalendergeschichten*, Storm *Immensee*, Kafka *Die Verwandlung*, Hoffmann *Der Sandmann*, và Marcus Aurelius *Selbstbetrachtungen* (Meditations).
- **3 Sách Ngữ pháp & Lộ trình 12 tháng A2 → B2** viết bằng tiếng Việt.
- **AI Gia sư tiếng Đức (`assistant.koplugin`)**: cấu hình sẵn 5 nút tiếng Việt với Gemini 2.5 Flash.
- **60 Thẻ màn hình chờ (600×800 grayscale)**: 30 thẻ ngữ pháp + 30 thẻ từ vựng B1–B2.

## Cài đặt nhanh trên Ubuntu
1. Clone repo này (hoặc tải file `kindle-deutsch-bundle.tar.gz` trong mục **Releases**):
```bash
git clone https://github.com/chuchodibo/kindle-deutsch.git
cd kindle-deutsch
```
2. Cắm Kindle 10th Gen vào máy Ubuntu qua cáp USB, rồi chạy:
```bash
chmod +x install.sh
./install.sh
```
3. Xem hướng dẫn thiết lập 4 bước trong KOReader tại [`docs/HUONG_DAN_CAI_DAT.md`](docs/HUONG_DAN_CAI_DAT.md).
