# HƯỚNG DẪN SỬ DỤNG REJOIN MANAGER (bản đầy đủ — có app APK)

Hệ thống gồm 3 mảnh, mỗi mảnh một việc:

| Mảnh | Chạy ở đâu | Việc gì |
|---|---|---|
| **Agent** (agent.py + menu.py) | Termux trên máy ảo | **NÃO** — đo UDP phát hiện rớt, tự rejoin vào game, đo CPU/RAM/GPU, chụp màn hình |
| **Web** (server.py trên Render) | rejoin-manager.onrender.com | **BẢNG ĐIỀU KHIỂN** — thẻ acc, nút vào game, cài đặt Discord, tài khoản |
| **App APK** (Rejoin Tool) | Máy ảo (cài từ web) | **CỬA SỔ** — mở web full màn hình như app thật, icon ngoài màn hình |
| **Discord** | Máy nào cũng xem được | **BÁO CÁO** — tin có dấu + ảnh màn hình khi có sự kiện |

> Quan trọng: **não là agent Termux**. App/web chỉ bấm tay + xem. Agent tắt = không tự rejoin.

---

## PHẦN 1 — CÀI TỪ ĐẦU TRÊN MÁY ẢO (làm 1 lần)

### Bước 1. Cài agent (3 lệnh, dán TỪNG LỆNH MỘT)

```bash
pkg install python wget -y
wget -O ~/setup.sh https://raw.githubusercontent.com/acclon818-spec/rejoin-manager/main/setup.sh
sh ~/setup.sh
```

### Bước 2. Trả lời wizard (máy ảo cloud phone)

| Câu hỏi | Trả lời |
|---|---|
| openssl.cnf | **Enter** (giữ mặc định) |
| Ngưỡng UDP gói/giây | **10** (máy ảo cloud) — điện thoại thật 10-15 |
| Giây grace xác nhận rớt | Enter (10) |
| Gửi báo cáo mỗi bao nhiêu giây | **5** (tin Discord nhanh) hoặc Enter (10) |
| Chụp màn hình gửi Discord | Enter (có) |
| KIỂU REJOIN | **1) Vào thẳng game** ← quan trọng nhất! |
| Tự dọn app nền trước rejoin | y (nếu máy có root/ADB) hoặc Enter |
| Mở menu ngay | Enter |

### Bước 3. Chạy agent nền

Trong menu: bấm **2** (Chạy nền). Xong — agent tự chạy, tự rejoin khi acc rớt.

> Mở lại menu sau này: gõ `rejoin`

---

## PHẦN 2 — WEB: TẠO TÀI KHOẢN + THÊM ACC

### Bước 4. Tạo tài khoản chủ web

- Mở web → lần đầu hiện màn **"TẠO TÀI KHOẢN CHỦ WEB"** → đặt tên + mật khẩu
- Người tạo đầu tiên là chủ — ai vào sau chỉ đăng nhập được
- **Đăng nhập KHÔNG tự lưu**: đóng trình duyệt là thoát (bảo mật, không ai cầm link vào được)

### Bước 5. Đặt biến môi trường trên Render (khóa an toàn + không mất tk)

Vào dashboard.render.com → dịch vụ → **Environment** → thêm:

| Biến | Giá trị | Tác dụng |
|---|---|---|
| `REJOIN_ADMIN_USER` | tên tk | Tự tạo lại tk khi Render restart |
| `REJOIN_ADMIN_PASS` | mật khẩu mạnh | (cặp này luôn đi cùng nhau) |
| `REJOIN_GIST_TOKEN` | GitHub PAT (quyen **gist**) | **Sao lưu mọi dữ liệu** — deploy không mất gì |
| `REJOIN_SETUP_CODE` | mã bí mật | (tùy chọn) khóa màn tạo tk |

Token GitHub: github.com → Settings → Developer settings → Personal access tokens (classic) → Generate → tick **gist** → No expiration → copy `ghp_...`

### Bước 6. Thêm acc

Web → **+ Thêm tài khoản**:
- **Tên tài khoản**: tên Roblox (vd `acc1`)
- **Place ID**: số game. **Blox Fruits = `2753915549`**
- Hoặc dán **link** game/private server vào ô link — tool tự tách ID
- **Tự động**: Bật (để auto rejoin)

---

## PHẦN 3 — CÀI APP APK TRÊN MÁY ẢO

1. Chrome trên máy ảo mở:
   ```
   https://rejoin-manager.onrender.com/static/rejoin.apk
   ```
2. Chrome tải về → bấm file → cho phép cài app không xác định → **Cài**
3. Màn hình chính có icon **Rejoin Tool** → bấm vào → đăng nhập 1 lần

**Dùng app:**
- Thẻ acc: chấm xanh = đang treo, đỏ = rớt, vàng = đang mở lại
- **▶ Vào game** = rejoin tay acc đó ngay
- Công tắc **Tự động** = bật/tắt auto từng acc
- **✎** sửa acc · **🗑** xoá acc
- App tự thử lại 8 lần khi server Render đang ngủ (đợi ~1-2 phút)

---

## PHẦN 4 — MENU TERMUX HÀNG NGÀY (gõ `rejoin`)

| Bấm | Chức năng |
|---|---|
| 1 | Chạy agent trực tiếp (thấy log, Ctrl+C dừng) |
| 2 | **Chạy nền** ← dùng cái này hằng ngày |
| 3 | Dừng agent nền |
| 4 | Xem log |
| 5 | Tạo config mới |
| 6 | Sửa config (đổi game / thêm acc / kiểu rejoin / tốc độ báo) |
| 7 | Xem config |
| 8 | Kiểm tra máy |
| 9 | Chẩn đoán rớt/kick |
| 10 | Xem RAM/CPU/GPU |
| 11 | Dọn app nền & tăng tốc |
| 12 | Thử chụp màn hình (test ảnh Discord) |
| 0 | Thoát |

Mẹo tăng tốc: bấm 11 thường xuyên · Roblox đồ hoạ mức thấp (1-3) · restart máy ảo 1-2 lần/tuần · gói 4GB RAM trở lên.

---

## PHẦN 5 — DISCORD (thông báo có dấu + ảnh game)

1. Web → Cài đặt → **Thông báo Discord**: bật → dán webhook → **Gửi thử** → **Lưu**
2. Tick sự kiện cần nhận: Tự động rejoin / Rejoin tay / Mất kết nối / Online lại / Quá tải
3. Ngưỡng quá tải: 90% (chỉ báo khi CPU vượt ngưỡng)
4. **Ảnh màn hình trong game**: máy ảo phải **bật root** (Redfinger/VMOS: Settings → Root → ON) rồi restart agent (3 → 2). Test bằng menu 12.
5. Trễ chụp ảnh: mặc định 6-8 giây sau khi rớt (config `screenshot_delay`)

---

## PHẦN 6 — KHI CÓ SỰ CỐ

| Triệu chứng | Xử lý |
|---|---|
| Acc rớt mà KHÔNG tự rejoin | 1) Web: Tự động rejoin BẬT chưa, Lưu chưa? 2) Cột Tự động của acc Bật chưa? 3) Agent chạy nền chưa (menu 2)? |
| Rejoin CHỈ mở Roblox, không vào game | Menu 6 → kiểu rejoin phải là **Vào thẳng game** · Place ID đúng `2753915549` chưa? · Đợi 40s agent tự thử link kế (4 kiểu) — xem log menu 4 |
| Tin Discord KHÔNG có ảnh game | Đọc dòng "Ảnh màn hình: ❌ ..." trong chính tin đó · Lý do phổ biến: chưa root → bật Root → 3 → 2 · Test menu 12 |
| Web hỏi đăng nhập lại / tk mất | Đặt `REJOIN_ADMIN_USER` + `REJOIN_ADMIN_PASS` trên Render |
| Deploy xong mất hết acc/cài đặt | Đặt `REJOIN_GIST_TOKEN` — tool tự sao lưu mỗi phút + tự khôi phục khi boot |
| Web mở chậm / app báo chưa kết nối | Render free ngủ sau 15 phút — mở lại là dậy (~1 phút); app tự thử lại 8×15s |
| Máy ảo giật lag | Menu 11 dọn nền · đồ hoạ thấp · restart máy ảo · không mở nhiều Termux |
| Cập nhật tool bản mới | `sh ~/setup.sh` → menu → **3** → **2** (config giữ nguyên) |

---

## QUY TẮC VÀNG

1. **1 máy ảo = 1 acc = 1 agent** — muốn nhiều acc thì nhiều máy ảo, chung 1 web
2. **Rejoin CHỈ khi disconnect thật** — acc đang chơi ngon không bao giờ bị rejoin giữa chừng
3. **Cập nhật xong luôn 3 → 2** — code mới chỉ có hiệu lực khi agent khởi động lại
