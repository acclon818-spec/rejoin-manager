# LỆNH TỪNG CÁI MỘT — REJOIN MANAGER

> ⚠️ **CÁCH DÙNG FILE NÀY:** mỗi mục dưới đây là **MỘT LỆNH** — gõ (hoặc copy) **từng lệnh một** vào Termux rồi bấm Enter, **đợi lệnh trước chạy xong** rồi mới gõ lệnh sau. Đừng dán cả cụ!

---

# PHẦN 1 — CÀI ĐẶT LẦN ĐẦU (làm 1 lần duy nhất)

## Chuẩn bị trước (làm trên web, không phải Termux)

**Việc 0.** Mở repo GitHub thành công khai để máy ảo tải file được:
- Chrome → `github.com/acclon818-spec/rejoin-manager` → đăng nhập
- **Settings** → kéo xuống khu **Danger Zone** → **Change repository visibility** → chọn **Public** → gõ tên repo xác nhận

**Việc 0b.** Cài 2 app trong máy ảo cloud (qua Play Store trong máy ảo):
- **Roblox** → đăng nhập acc muốn treo
- **Termux** → KHÔNG phải bản Play Store! tải APK arm64-v8a tại `github.com/termux/termux-app/releases/latest`

## Bắt đầu gõ lệnh (mở app Termux trong máy ảo)

**Lệnh 1** — cập nhật danh sách gói (đợi 1–2 phút):
```
pkg update -y
```

**Lệnh 2** — cài Python và wget:
```
pkg install python wget -y
```

**Lệnh 3** — xin quyền đọc bộ nhớ (máy hỏi thì bấm **Cho phép**):
```
termux-setup-storage
```

**Lệnh 4** — tạo thư mục chứa tool:
```
mkdir -p ~/rejoin-agent
```

**Lệnh 5** — đi vào thư mục đó:
```
cd ~/rejoin-agent
```

**Lệnh 6** — tải file agent (bộ não canh game):
```
wget https://raw.githubusercontent.com/acclon818-spec/rejoin-manager/main/agent.py
```

**Lệnh 7** — tải file menu (menu điều khiển):
```
wget https://raw.githubusercontent.com/acclon818-spec/rejoin-manager/main/menu.py
```

**Lệnh 8** — kiểm tra 2 file đã về chưa:
```
ls
```
→ Phải thấy **agent.py** và **menu.py** hiện ra. Có = xong phần cài!

---

# PHẦN 2 — CHẠY TOOL (lần đầu và mọi lần sau)

**Lệnh 9** — vào thư mục tool:
```
cd ~/rejoin-agent
```

**Lệnh 10** — mở menu:
```
python3 menu.py
```

**Trong menu (bấm số rồi Enter):**
- Bấm **5** → tạo config:
  - Hỏi link web → bấm **Enter** (đã trỏ sẵn)
  - Hỏi tên máy → bấm **Enter**
  - Hỏi các câu sau → **Enter** hết cho tới câu tên acc
  - Hỏi **Ten acc** → gõ tên acc, ví dụ: `acc1`
  - Hỏi **place_id** → dán số game, ví dụ: `1099835739059298961`
  - Hỏi thêm acc nữa? → gõ `n`
  - Hỏi Lưu? → bấm **Enter** (đồng ý)
- Bấm **2** → agent chạy nền → hiện `✓ Agent chay nen (PID ...)`

**Lấy place_id ở đâu:** Chrome → roblox.com → vào trang game muốn treo → nhìn URL:
`roblox.com/games/1099835739059298961/Ten-Game` → dãy số vàng đó là place_id.

---

# PHẦN 3 — TRÊN WEB (điện thoại thật, không phải Termux)

**Việc 1.** Chrome → `https://rejoin-manager.onrender.com`
**Việc 2.** Đăng nhập `admin` / `admin`
**Việc 3.** Cuộn xuống khu **Tài khoản đăng nhập web** → bấm **Đổi mật khẩu** → đặt mật khẩu mới (nhớ rõ!)
**Việc 4.** Khu **Tự động rejoin**: công tắc BẬT (xanh) → bấm **Lưu**
**Việc 5.** (Tùy chọn) Discord: bật công tắc → dán webhook → **Gửi thử** → có tin → **Lưu**

Xong! Giờ acc hiện lên web, máy ảo tự canh 24/24.

---

# PHẦN 4 — LỆNH HAY DÙNG (mỗi cái 1 lệnh)

**Mở menu** (dùng cái này 99% thời gian):
```
python3 menu.py
```

Trong menu:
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

**Các lệnh gõ tay riêng lẻ (khi cần, không mở menu):**

Chạy agent trực tiếp:
```
python3 agent.py --config config.json
```

Chẩn đoán acc rớt/kick (đọc UDP, kết luận trạng thái):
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

Chạy 1 nhịp heartbeat rồi thoát (test nhanh):
```
python3 agent.py --once
```

Xem log liên tục (thoát: giữ Ctrl rồi bấm C):
```
tail -f ~/rejoin-agent/agent.log
```

Dừng agent đang chạy (cách 2 nếu không vào menu được):
```
pkill -f agent.py
```

---

# PHẦN 5 — CÁC TÌNH HUỐNG THƯỜNG GẶP

**Đổi game treo:**
1. `python3 menu.py` → bấm **6** → Enter qua các câu
2. Ở menu tài khoản: gõ `s` → chọn acc → dán place_id mới → gõ `0`
3. Hỏi lưu? → Enter
4. Bấm **3** (dừng) → bấm **2** (chạy lại)
5. Trên web: nút **Sửa** ở dòng acc đó → đổi Place ID → Lưu

**Thêm acc mới** = máy ảo MỚI (1 máy ảo = 1 acc):
1. Tạo máy ảo thứ 2 trên Redfinger/VMOS
2. Làm lại Phần 1 (Lệnh 1→8)
3. `python3 menu.py` → 5 → lúc hỏi tên máy đặt KHÁC, ví dụ `may-ao-02` → điền acc mới → bấm **2**
4. Trên web: **+ Thêm tài khoản** → điền acc mới + Thiết bị: `may-ao-02`

**Máy ảo hiện "mất kết nối" trên web:**
1. Mở máy ảo → mở Termux → `python3 menu.py`
2. Nhìn dòng "Agent:" dưới menu — nếu "khong chay" → bấm **2**
3. Đang chạy mà vẫn mất → bấm **4** xem log → chụp gửi tôi

**Nghi bị kick mà không tự rejoin:**
1. `python3 menu.py` → bấm **9** → đọc dòng UDP
2. UDP thấp (<3) mà kết luận `in_game` → bấm **6** → đổi udp_threshold thành `3` → **3** → **2**

**Quên mật khẩu web:**
1. Đợi/kích cho Render restart → web về admin/admin
2. Đăng nhập admin/admin → đặt lại mật khẩu → nhập lại webhook Discord

**Máy ảo restart (hiếm):** mở Termux → `python3 menu.py` → bấm **2**. Hết.
