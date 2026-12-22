#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DIST_DIR="$SCRIPT_DIR/dist/kindle"

echo "============================================================"
echo "  KINDLE-DEUTSCH INSTALLER (Kindle 10th Gen + KOReader)"
echo "============================================================"

if [ ! -d "$DIST_DIR" ]; then
    echo "Lỗi: Không tìm thấy thư mục $DIST_DIR"
    exit 1
fi

KINDLE_MOUNT="${1:-}"
if [ -z "$KINDLE_MOUNT" ]; then
    for cand in "/media/$USER/Kindle" "/media/$USER/KINDLE" "/run/media/$USER/Kindle" "/mnt/kindle"; do
        if [ -d "$cand" ] && [ -d "$cand/koreader" ]; then
            KINDLE_MOUNT="$cand"
            break
        fi
    done
fi

if [ -z "$KINDLE_MOUNT" ] || [ ! -d "$KINDLE_MOUNT" ]; then
    echo "Không tự động tìm thấy Kindle đang gắn qua USB."
    echo "Hãy cắm Kindle vào máy tính Ubuntu rồi chạy lại:"
    echo "  ./install.sh /media/$USER/Kindle"
    exit 1
fi

if [ ! -d "$KINDLE_MOUNT/koreader" ]; then
    echo "Cảnh báo: Không thấy thư mục $KINDLE_MOUNT/koreader."
    read -r -p "Bạn có chắc đây là thư mục gốc của Kindle? (y/N): " ans
    [[ "$ans" =~ ^[Yy]$ ]] || exit 1
fi

echo "Đã tìm thấy Kindle tại: $KINDLE_MOUNT"
echo "Dung lượng gói cài đặt: $(du -sh "$DIST_DIR" | cut -f1)"
echo "Dung lượng trống trên Kindle: $(df -h "$KINDLE_MOUNT" | awk 'NR==2{print $4}')"
echo ""

# Backup existing feed_config.lua if present
if [ -f "$KINDLE_MOUNT/koreader/news/feed_config.lua" ]; then
    cp "$KINDLE_MOUNT/koreader/news/feed_config.lua" "$KINDLE_MOUNT/koreader/news/feed_config.lua.bak"
    echo "Đã sao lưu feed_config.lua cũ -> feed_config.lua.bak"
fi

echo "Đang sao chép từ điển, plugin, sách có chú thích, giáo trình ngữ pháp & thẻ màn hình chờ..."
if command -v rsync >/dev/null 2>&1; then
    rsync -ah --info=progress2 "$DIST_DIR/" "$KINDLE_MOUNT/"
else
    cp -rv "$DIST_DIR/." "$KINDLE_MOUNT/"
fi

# Optional Gemini API key setup for AI Assistant
CONF_FILE="$KINDLE_MOUNT/koreader/plugins/assistant.koplugin/configuration.lua"
if [ -f "$CONF_FILE" ] && grep -q "YOUR_GEMINI_API_KEY" "$CONF_FILE"; then
    echo ""
    echo "Tùy chọn: Kích hoạt AI Gia sư tiếng Đức (assistant.koplugin) với Gemini API (miễn phí tại https://aistudio.google.com/apikey)"
    read -r -p "Nhập Gemini API Key (hoặc nhấn Enter để bỏ qua và cấu hình sau): " GEMINI_KEY
    if [ -n "$GEMINI_KEY" ]; then
        sed -i "s|YOUR_GEMINI_API_KEY|$GEMINI_KEY|g" "$CONF_FILE"
        echo "Đã lưu Gemini API Key vào assistant.koplugin/configuration.lua!"
    fi
fi

echo ""
echo "Đang đồng bộ dữ liệu đĩa (sync)..."
sync
echo ""
echo "HOÀN TẤT! Bạn có thể ngắt kết nối (Eject) Kindle an toàn và khởi động lại KOReader."
echo "Xem hướng dẫn chi tiết trong file: docs/HUONG_DAN_CAI_DAT.md"
echo "Hoặc mở ngay sách '03_Lo_Trinh_A2_B2_Va_Huong_Dan_Kindle.epub' trên Kindle!"
