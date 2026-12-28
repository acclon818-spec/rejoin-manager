# LỆNH & VIỆC CẦN LÀM — REJOIN MANAGER

## ▦ TỔNG QUAN 3 THỨ

| Thứ | Ở đâu | Cài gì |
|---|---|---|
| Web quản lý | Render (đã xong ✓) | không cần cài |
| Roblox + acc treo | Máy ảo cloud | cài qua Play Store |
| Agent (canh game) | Termux trong máy ảo | 2 file: agent.py, menu.py |

---

## 1️⃣ LẦN ĐẦU — CÀI VÀO MÁY ẢO CLOUD

**Cài app:**
- Play Store (trong máy ảo): **Roblox** → đăng nhập acc treo
- Chrome (trong máy ảo): tải **Termux** arm64-v8a từ `github.com/termux/termux-app/releases/latest` → cài

**Mở Termux, gõ lần lượt:**
```bash
pkg update -y
pkg install python wget -y
termux-setup-storage
mkdir -p ~/rejoin-agent
cd ~/rejoin-agent
wget https://raw.githubusercontent.com/acclon818-spec/rejoin-manager/main/agent.py
wget https://raw.githubusercontent.com/acclon818-spec/rejoin-manager/main/menu.py
```

*(Nếu repo chưa Public: đăng nhập GitHub trên Chrome → vào file → nút Raw → tải về → `mv /storage/emulated/0/Download/agent.py ~/rejoin-agent/` — làm 2 file)*

**Lấy place_id game:** Chrome → roblox.com → vào game muốn treo → copy SỐ trong URL:
`roblox.com/games/1099835739059298961/...` → số đó là place_id

---

## 2️⃣ CHẠY TOOL (qua MENU — không cần nhớ lệnh)

```bash
cd ~/rejoin-agent
python3 menu.py
```

Trong menu:
- Bấm **5** → Tạo config: Enter qua hết (web đã trỏ sẵn), chỉ điền **tên acc** + **place_id**
- Bấm **2** → Chạy nền (tự wake-lock, tắt Termux vẫn chạy)

XONG! Agent tự canh game 24/24, rớt là tự rejoin.

---

## 3️⃣ TRÊN WEB (điện thoại thật)

Mở `https://rejoin-manager.onrender.com`:
- Đăng nhập `admin` / `admin` → **đổi mật khẩu ngay** (cuộn xuống "Tài khoản đăng nhập web")
- **Tự động rejoin: BẬT** → Lưu
- (Tùy chọn) Discord webhook → dán URL → Gửi thử → Lưu

---

## 4️⃣ HẰNG NGÀY

| Khi | Làm |
|---|---|
| Sáng/muốn xem | Mở web: acc còn 🟢 không? Máy còn "đang chạy"? |
| Acc 🔴 | Đợi 1 phút (auto rejoin tự xử) → vẫn đỏ thì bấm ⟳ Rejoin trên web |
| Không cần làm gì thêm | Máy ảo tự chạy, tắt điện thoại thật vẫn ok |

---

## 5️⃣ BẢNG LỆNH NHANH

**Menu (dùng cái này là đủ):**
```bash
cd ~/rejoin-agent && python3 menu.py
```
| Số | Chức năng |
|---|---|
| 1 | Chạy agent (thấy log trực tiếp, Ctrl+C dừng) |
| 2 | Chạy nền |
| 3 | Dừng nền |
| 4 | Xem log |
| 5 | Tạo config mới |
| 6 | Sửa config (đổi game/acc) |
| 7 | Xem config |
| 8 | Kiểm tra máy |
| 9 | Chẩn đoán rớt/kick |
| 10 | Xem RAM/CPU/GPU |
| 0 | Thoát |

**Gõ tay (khi không mở menu):**
```bash
cd ~/rejoin-agent
python3 agent.py --config config.json    # chạy trực tiếp
python3 agent.py --diagnose              # chẩn đoán rớt
python3 agent.py --stats                 # RAM/CPU/GPU
python3 agent.py --check                 # kiểm tra quyền
python3 agent.py --once                  # chạy 1 nhịp test
tail -f agent.log                        # xem log liên tục
pkill -f agent.py                        # dừng agent
```

---

## 6️⃣ CÁC THAY ĐỔI THƯỜNG GẶP

| Muốn | Làm |
|---|---|
| **Đổi game** | menu → 6 → s (sửa place_id) → lưu → 3 → 2. Web: Sửa acc đó → đổi Place ID |
| **Thêm acc mới** | Máy ảo mới: cài Roblox+Termux+2 file → menu 5 (tên máy khác: may-ao-02) → 2. Web: + Thêm tài khoản |
| **Bớt acc** | Web: Xoá acc. Máy ảo: menu 6 → x (xoá) → 3 → 2 |
| **Nghỉ treo** | Web: tắt "Tự động rejoin" + Lưu. Hoặc máy ảo: menu 3 |
| **Máy ảo mất kết nối** | Mở máy ảo → Termux → menu → coi "Agent:" dòng dưới → không chạy thì bấm 2 |
| **Nghi kick không rejoin** | menu → 9 (chẩn đoán) → đọc UDP → UDP<3 mà vẫn in_game: menu 6 giảm udp_threshold về 3 |
| **Quên mật khẩu web** | Web về admin/admin (Render reset) → đăng nhập → đặt lại |

---

## 7️⃣ CẦM LẠI KHI MÁY ẢO KHỞI ĐỘNG LẠI

Máy ảo cloud restart (hiếm): mở Termux → `cd ~/rejoin-agent` → `python3 menu.py` → **2**. Hết.
