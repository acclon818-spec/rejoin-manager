# LỆNH TỪNG CÁI MỘT — REJOIN MANAGER (bản gọn — có setup tự động)

> ⚠️ **CÁCH DÙNG FILE NÀY:** mỗi mục là **MỘT LỆNH** — gõ (hoặc copy) **từng lệnh một** vào Termux, bấm Enter, **đợi chạy xong** rồi mới gõ lệnh sau. Đừng dán cả cụ!

---

# PHẦN 1 — CÀI ĐẶT: CHỈ 3 LỆNH

## Chuẩn bị trước (không phải Termux)

**Việc 0.** Mở repo GitHub thành Public (để máy ảo tải file được):
- Chrome → `github.com/acclon818-spec/rejoin-manager` → đăng nhập
- **Settings** → kéo xuống **Danger Zone** → **Change repository visibility** → **Public** → gõ tên repo xác nhận

**Việc 0b.** Cài 2 app trong máy ảo cloud:
- **Roblox** (Play Store trong máy ảo) → đăng nhập acc muốn treo
- **Termux** — tải APK **arm64-v8a** tại `github.com/termux/termux-app/releases/latest` (KHÔNG dùng bản Play Store)

## 3 lệnh cài (mở app Termux trong máy ảo)

**Lệnh 1** — cài python + wget (đợi 1–2 phút):
```
pkg install python wget -y
```

**Lệnh 2** — tải bộ cài tự động:
```
wget -O ~/setup.sh https://raw.githubusercontent.com/acclon818-spec/rejoin-manager/main/setup.sh
```

**Lệnh 3** — chạy bộ cài (tự làm phần còn lại: tải tool, tạo lệnh tắt):
```
sh ~/setup.sh
```

Bộ cài tự hỏi "Mo menu ngay bay gio?" → bấm **Enter** là vào menu luôn!

> 💡 Sau này muốn **cập nhật tool bản mới**: chỉ cần chạy lại Lệnh 3 (`sh ~/setup.sh`).

---

# PHẦN 2 — TRONG MENU (bấm số + Enter)

Nếu chưa vào menu:
```
rejoin
```
*(hoặc: `cd ~/rejoin-agent` rồi `python3 menu.py` — nếu gõ `rejoin` báo không có lệnh, mở lại Termux 1 lần là được)*

**Lần đầu — tạo config:**
- Bấm **5** → hỏi gì **Enter** nấy (link web đã trỏ sẵn Render)
- Chỉ điền 2 chỗ: **Ten acc** (vd `acc1`) và **place_id** (số trong URL game: `roblox.com/games/1099835739059298961/...`)
- Mới có 2 câu hỏi thêm:
  - **Kiểu rejoin**: `1` = vào thẳng game (mặc định Enter) · `2` = **chỉ mở app Roblox** (không vào thẳng game)
  - Khi điền acc: có thể dán **LINK server** thay cho số place_id — link share/private (`...?gameInstanceId=...` hoặc `...?privateServerLinkId=...`) tool tự tách place_id + server, **acc sẽ join đúng server đó**
- Hỏi thêm acc nữa? → `n` → hỏi Lưu? → **Enter**

**Chạy tool:**
- Bấm **2** → hiện `✓ Agent chay nen (PID ...)` → XONG!

Đóng Termux, tắt điện thoại thoải mái — máy ảo tự canh game 24/24.

---

# PHẦN 3 — TRÊN WEB (điện thoại thật)

**Việc 1.** Chrome → `https://rejoin-manager.onrender.com`
**Việc 2.** Đăng nhập `admin` / `admin`
**Việc 3.** Cuộn xuống **Tài khoản đăng nhập web** → **Đổi mật khẩu**
**Việc 4.** **Tự động rejoin: BẬT** → **Lưu**
**Việc 5.** (Tùy chọn) Discord: bật công tắc → dán webhook → **Gửi thử** → **Lưu**

**Cài web THÀNH APP trên máy ảo (giống tool rejoin có nút bấm):**

**Cách 1 — APK thật (khuyên dùng):**
1. Chrome trên máy ảo mở: `https://rejoin-manager.onrender.com/static/rejoin.apk`
2. Chrome tải về → bấm file tải → máy hỏi "Cài ứng dụng không xác định?" → **Cho phép** → **Cài**
3. Màn hình chính có icon **Rejoin Tool** — bấm vào là web quản lý full màn hình (như app thật)
4. Đăng nhập 1 lần — app nhớ đăng nhập, lần sau mở là vào thẳng

**Cách 2 — lối tắt Chrome:**
1. Mở Chrome trên máy ảo → vào địa chỉ web của ní
2. Đăng nhập → giao diện mobile tự hiện dạng **thẻ acc kiểu app** (chấm trạng thái, nút ▶ Vào game, công tắc Tự động)
3. Chrome → menu ⋮ → **Thêm vào Màn hình chính** → đặt tên "Rejoin"

**Lưu ý:** APK chỉ là "bảng điều khiển" hiển thị web — **não rejoin vẫn là agent Termux** (phải giữ agent chạy nền như cũ). App tự thử lại 8 lần × 15s khi server Render đang ngủ.

---

# PHẦN 4 — DÙNG HẰNG NGÀY

| Khi | Gõ gì / làm gì |
|---|---|
| Mở menu tool | `rejoin` (trong Termux máy ảo) |
| Xem acc trên web | Chrome → link Render |
| Acc 🔴 trên web | Đợi 1 phút → vẫn đỏ: bấm ⟳ Rejoin trên web |

---

# PHẦN 5 — BẢNG MENU (để đối chiếu)

| Bấm | Chức năng |
|---|---|
| 1 | Chạy agent trực tiếp (thấy log, Ctrl+C dừng) |
| 2 | Chạy nền |
| 3 | Dừng agent nền |
| 4 | Xem log |
| 5 | Tạo config mới |
| 6 | Sửa config (đổi game / thêm bớt acc) |
| 7 | Xem config |
| 8 | Kiểm tra máy |
| 9 | Chẩn đoán rớt/kick |
| 10 | Xem RAM/CPU/GPU |
| 11 | Dọn app nền & tăng tốc |
| 0 | Thoát |

### Tăng tốc máy ảo (mục 11)

- Dọn nền cần **ADB** (config mode adb) hoặc **root** (local) — không có thì tool báo rõ và gợi ý cách khác
- Bật **tự dọn trước mỗi lần rejoin**: menu 5 hoặc 6 → câu "Tự dọn app nền trước khi rejoin?" → `y`
- App được GIỮ lại: Roblox, Termux, bàn phím, launcher, Play Store, app cloud phone — chỉ force-stop app thứ 3 vô dụng (Facebook, TikTok...)
- Mẹo không cần tool: Roblox → Cài đặt → Đồ hoạ mức **THẤP (1-3)** · khởi động lại máy ảo 1-2 lần/tuần (hiệu quả nhất) · chọn gói 4GB RAM trở lên

---

# PHẦN 6 — LỆNH GÕ TAY RIÊNG LẺ (khi cần)

Chạy agent trực tiếp:
```
python3 agent.py --config config.json
```

Chẩn đoán acc rớt/kick:
```
python3 agent.py --diagnose
```

Xem RAM/CPU/GPU:
```
python3 agent.py --stats
```

Kiểm tra quyền đọc máy:
```
python3 agent.py --check
```

Chạy 1 nhịp rồi thoát (test nhanh):
```
python3 agent.py --once
```

Xem log liên tục (thoát: Ctrl+C):
```
tail -f ~/rejoin-agent/agent.log
```

Dừng agent (cách 2 nếu không vào menu được):
```
pkill -f agent.py
```

Cập nhật tool bản mới:
```
sh ~/setup.sh
```

---

# PHẦN 7 — TÌNH HUỐNG THƯỜNG GẶP

**Đổi game treo:**
1. `rejoin` → bấm **6** → Enter qua hết
2. Gõ `s` → chọn acc → dán place_id mới → gõ `0` → Enter (lưu)
3. Bấm **3** rồi bấm **2**
4. Web: **Sửa** dòng acc đó → đổi Place ID → Lưu

**Thêm acc mới** (= máy ảo MỚI, 1 máy ảo = 1 acc):
1. Tạo máy ảo thứ 2 → cài Roblox + đăng nhập acc mới
2. Làm lại 3 lệnh ở Phần 1
3. `rejoin` → bấm **5** → tên máy đặt KHÁC (vd `may-ao-02`) → điền acc mới → bấm **2**
4. Web: **+ Thêm tài khoản** → Thiết bị: `may-ao-02`

**Máy ảo hiện "mất kết nối" trên web:**
1. Mở máy ảo → Termux → `rejoin`
2. Nhìn dòng "Agent:" dưới menu — "khong chay" → bấm **2**
3. Vẫn không được → bấm **4** xem log → chụp gửi tôi

**Nghi kick mà không tự rejoin:**
1. `rejoin` → bấm **9** → đọc dòng UDP
2. UDP < 3 mà kết luận `in_game` → bấm **6** → đổi udp_threshold thành `3` → **3** → **2**

**Quên mật khẩu web:** đợi Render restart → web về admin/admin → đăng nhập → đặt lại mật khẩu + webhook

**Máy ảo restart (hiếm):** mở Termux → `rejoin` → bấm **2**
