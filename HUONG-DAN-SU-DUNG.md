# HƯỚNG DẪN SỬ DỤNG — REJOIN MANAGER (chi tiết từ A đến Z)

---

## ⚡ LỘ TRÌNH TỪ ĐẦU (bản mới nhất — web đã có trên Render)

> Trạng thái hiện có: **Web đã live** tại `https://rejoin-manager.onrender.com` (Render), **code đã trên GitHub** `acclon818-spec/rejoin-manager` (có `menu.py` — menu tiếng Việt điều khiển mọi thứ). Còn lại chỉ là lắp phần máy ảo + agent.

### PHẦN 1 — Chuẩn bị máy ảo cloud (trên điện thoại thật)
1. Play Store → cài **Redfinger** (hoặc VMOS Cloud) → đăng ký → tạo máy ảo (free trial ~6 giờ)

### PHẦN 2 — Trong máy ảo (mở qua app cloud phone)
2. Play Store **trong máy ảo** → cài **Roblox** → đăng nhập acc muốn treo
3. Chrome **trong máy ảo** → `github.com/termux/termux-app/releases/latest` → tải APK **arm64-v8a** → cài (cho phép nguồn không xác định)
4. Mở Termux:
```bash
pkg update -y && pkg install python wget -y
termux-setup-storage    # bấm Cho phép
```

### PHẦN 3 — Tải tool vào Termux (trong máy ảo)
5. Chrome trong máy ảo → đăng nhập GitHub (`acclon818-spec`) → vào repo `rejoin-manager` → mở lần lượt file `agent.py`, `menu.py` → bấm nút **Raw** → giữ để tải về (vào thư mục Download)
   (Muốn nhanh hơn: đổi repo sang **Public** trong Settings → rồi trong Termux chạy `wget https://raw.githubusercontent.com/acclon818-spec/rejoin-manager/main/agent.py` và tương tự `menu.py`)
6. Vào Termux:
```bash
mkdir -p ~/rejoin-agent
mv /storage/emulated/0/Download/agent.py ~/rejoin-agent/
mv /storage/emulated/0/Download/menu.py ~/rejoin-agent/
cd ~/rejoin-agent
```

### PHẦN 4 — Tạo config + chạy (qua MENU, không cần gõ nano)
7. `python3 menu.py` → chọn **5** (Tạo config):
   - Link web: **Enter** (đã trỏ sẵn Render)
   - Tên máy: Enter hoặc đặt `may-ao-01`
   - Các câu sau: Enter hết
   - **Tên acc**: tên hiển thị → **place_id**: số trong URL game `roblox.com/games/1099835739059298961/...`
8. Menu → chọn **2** (Chạy nền — tự giữ wake-lock, tắt Termux vẫn chạy)

### PHẦN 5 — Trên web (từ điện thoại thật)
9. Chrome → `https://rejoin-manager.onrender.com` → đăng nhập **admin / admin**
10. **Đổi mật khẩu ngay**: cuộn xuống "Tài khoản đăng nhập web" → Đổi mật khẩu
11. Cài đặt: **Tự động rejoin BẬT** → Lưu; (tùy chọn) Discord webhook → Gửi thử

### PHẦN 6 — Kiểm tra trọn vòng
12. Trong máy ảo: mở Roblox, vào game → web hiện acc **🟢 xanh** + máy hiện RAM/CPU/GPU
13. Tắt hẳn app Roblox (hoặc để bị kick) → ~20–30 giây: web **🔴 đỏ** → **🟡 vàng** (tự mở lại game) → **🟢 xanh** ✅

### PHẦN 7 — Dùng hằng ngày
- Nằm xem web từ điện thoại thật: bấm **Rejoin** từng acc hoặc **Rejoin tất cả**
- Trong máy ảo, mọi việc qua menu: `python3 menu.py` (3=dừng, 4=xem log, 6=sửa acc, 9=chẩn đoán rớt, 10=xem RAM/CPU/GPU)
- **1 máy ảo = 1 acc**; thêm acc → tạo máy ảo mới, cài lại Phần 2–4 (tên máy khác nhau), cùng trỏ 1 web
- Quên mật khẩu web: Render restart làm database reset → web về admin/admin → vào đặt lại

---

## 0. Hiểu tool trước khi làm (đọc 2 phút)

Tool gồm **2 phần**, chạy ở 2 nơi khác nhau:

| Phần | Thư mục | Chạy ở đâu | Làm gì |
|---|---|---|---|
| **Dashboard** | `rejoin-manager/` | PC / VPS / chính điện thoại | Trang web quản lý: xem acc online/rớt/rejoin, nút rejoin, thống kê, RAM/CPU/GPU, nhật ký |
| **Agent** | `rejoin-agent/` | Điện thoại / cloud phone (Termux) | Đứng canh game Roblox: phát hiện rớt/kick → tự mở lại game, chụp màn hình gửi Discord |

**Quy tắc vàng cần nhớ:**

> **1 máy (cloud phone) = 1 acc Roblox = 1 agent.**
> Muốn treo 5 acc thì cần 5 máy cloud phone, mỗi máy đăng nhập 1 acc Roblox và chạy 1 agent.
> Tất cả các agent cùng trỏ về **1 dashboard duy nhất** → dashboard hiện gộp tất cả.

Vì sao? Roblox trên Android chỉ chạy 1 app với 1 acc đang đăng nhập. Đó cũng là cách trong video: mỗi instance Redfinger treo 1 acc.

**Mạch hoạt động:**
```
Agent (máy chơi game)  ──mỗi 10 giây báo "còn sống"──►  Dashboard (8787)
Agent                        ◄────nhận lệnh rejoin────  Dashboard
Agent  ──ảnh chụp + báo disconnect──►  Discord webhook
```

---

## PHẦN A — Chạy TẤT CẢ trên 1 điện thoại / cloud phone (đơn giản nhất)

Cách này: dashboard và agent cùng chạy trong Termux trên chính máy chơi game.

### Bước 1 — Cài Termux

**Nếu là cloud phone (Redfinger, MuMu...):**
1. Mở trình duyệt **trong cloud phone**, vào:
   `https://github.com/termux/termux-app/releases/latest`
2. Tải file **termux-app_v0.118.3+github-debug_arm64-v8a.apk** (đa số máy đều arm64-v8a)
3. Vào File manager, bấm file APK vừa tải → **Cài đặt**. Nếu máy hỏi "cho phép cài từ nguồn không xác định" → Cho phép.
4. Mở Termux, giữ màn hình tầm 2–3 giây cho nó khởi động xong (lần đầu hơi lâu).

> ⚠️ Đừng cài Termux từ Google Play — bản đó cũ và lỗi, dùng bản GitHub ở trên.

**Nếu là điện thoại thật:** làm y hệt, tải APK về máy rồi cài.

### Bước 2 — Cài Python trong Termux

Mở Termux, gõ từng dòng (sau mỗi dòng bấm Enter, chờ xong dòng trước):

```bash
pkg update -y
pkg install python -y
```

Xong kiểm tra:
```bash
python3 --version
```
In ra `Python 3.x.x` là OK.

### Bước 3 — Đưa file tool vào máy

1. Tải file **rejoin.zip** (59KB — có sẵn trong hội thoại này, bấm tải về) vào máy.
2. Cài **ZArchiver** từ Play Store để giải nén (hoặc dùng trình giải nén có sẵn của máy).
3. Mở ZArchiver → tìm `rejoin.zip` ở thư mục Download → bấm vào → **Giải nén vào đây** (Extract here).
   → Ra 2 thư mục: `rejoin-manager` và `rejoin-agent`.

**Đưa 2 thư mục đó vào Termux:**

4. Trong Termux gõ:
```bash
termux-setup-storage
```
   → Máy hiện popup hỏi quyền bộ nhớ → **Cho phép**.

5. Copy vào Termux:
```bash
cp -r /storage/emulated/0/Download/rejoin-manager ~/
cp -r /storage/emulated/0/Download/rejoin-agent ~/
```

Kiểm tra:
```bash
ls ~/
```
Phải thấy `rejoin-manager` và `rejoin-agent`.

### Bước 4 — Chạy Dashboard

```bash
cd ~/rejoin-manager
python3 server.py
```

Nếu thấy dòng kiểu `Serving HTTP on 0.0.0.0 port 8787 ...` là đã chạy. **ĐỪNG tắt Termux này.**

Mở trình duyệt (Chrome) trong máy, vào:
```
http://localhost:8787
```
→ Hiện trang **Rejoin Manager** là thành công! 🎉

### Bước 5 — Chạy Agent (cần terminal thứ 2)

Agent cần chạy song song với dashboard, nên phải có thêm 1 cửa sổ Termux:

- **Vuốt từ mép trái màn hình vào giữa** → hiện thanh bên → bấm **NEW SESSION**.
- Giờ có 2 tab Termux: tab 1 đang chạy dashboard, tab 2 ta dùng cho agent.

Trong tab 2, gõ:
```bash
cd ~/rejoin-agent
cp config.termux.json config.json
nano config.json
```

Cần sửa 1 chỗ duy nhất: dòng `"dashboard"` đổi thành:

```json
"dashboard": "http://127.0.0.1:8787",
```

Và sửa `accounts` thành acc thật của ní (xem **Phần D** để lấy place_id):

```json
"accounts": [
  { "username": "acc1", "place_id": "1099835739059298961", "job_id": "" }
]
```

(`username` chỉ là tên hiển thị, đặt gì cũng được. `place_id` là ID của game.)

Lưu file: bấm **Ctrl** trên thanh phím dưới (hoặc Volume Down + O... trong Termux phím Ctrl nằm ở thanh dưới màn hình) → gõ `O` → Enter. Thoát: Ctrl → `X`.

Chạy agent:
```bash
python3 agent.py --config config.json
```

Nếu thấy nó in heartbeat mỗi ~10 giây là OK. **Cũng đừng tắt tab này.**

### Bước 5b — MENU điều khiển trong Termux (khuyên dùng — dễ nhất)

Thay vì sửa config bằng nano và gõ lệnh tay, tool có sẵn **menu tiếng Việt**:

```bash
cd ~/rejoin-agent
python3 menu.py
```

Menu cho chọn bằng số:

| Chọn | Làm gì |
|---|---|
| **1** | Chạy agent ngay (Ctrl+C để dừng) |
| **2** | Chạy agent **nền** — tắt Termux vẫn chạy, tự giữ wake-lock |
| **3** | Dừng agent nền |
| **4** | Xem log agent nền |
| **5** | **Tạo config mới** — hỏi từng bước, Enter = dùng mặc định |
| **6** | Sửa config: đổi link web, tên máy, thêm/sửa/xoá acc, đổi place_id |
| **7** | Xem config hiện tại |
| **8 / 9 / 10** | Kiểm tra máy / chẩn đoán rớt / xem RAM-CPU-GPU |

Mặc định trong menu đã trỏ sẵn web Render (`https://rejoin-manager.onrender.com`) — khi tạo config chỉ cần điền place_id của game là chạy được.

### Bước 6 — Kiểm tra trên dashboard

Quay lại Chrome `http://localhost:8787`:
- Sau ~30 giây, máy `dien-thoai-01` hiện lên với RAM/CPU/GPU
- Acc `acc1` hiện màu xanh **ONLINE** (khi đang mở Roblox) hoặc xám **OFFLINE** (khi chưa mở game)

> Lưu ý: acc chỉ hiện ONLINE khi app Roblox đang chạy game trên máy đó. Muốn treo acc → mở app Roblox, vào game, để nguyên.

### Bước 7 — Bật tự rejoin

Trên dashboard, khu **Cài đặt**:
- Bật **Tự động rejoin** ✅ (bắt buộc — không bật thì chỉ rejoin tay)
- **Thời gian nghỉ giữa 2 lần rejoin**: giữ 60 giây (mặc định) là ổn

**Bấm Lưu.**

Đây là điều quan trọng nhất của tool này:

> **Tự rejoin CHỈ xảy ra khi acc bị disconnect THẬT** (mất mạng, bị kick, server đóng, app văng).
> **KHÔNG có hẹn giờ** — acc đang chơi ngon lành sẽ KHÔNG bao giờ bị mở lại giữa chừng.
> Cách phát hiện: đo lưu lượng UDP của máy. Đang trong game = UDP ≥ 5 gói/giây. Bị kick = UDP = 0 dù app vẫn mở.

### Bước 8 — Bật thông báo Discord (có ảnh chụp màn hình)

**8.1. Lấy webhook Discord (làm trên máy nào cũng được):**
1. Mở Discord → vào server của ní (hoặc tạo server mới)
2. Chọn kênh muốn nhận thông báo → bấm **⚙ Cài đặt kênh**
3. **Tích hợp** (Integrations) → **Tạo webhook** → bấm vào webhook vừa tạo
4. Đặt tên, chọn avatar nếu thích → **Sao chép URL webhook**
   → URL dạng: `https://discord.com/api/webhooks/1234.../abcXYZ...`

**8.2. Bật trong dashboard:**
- Khu Cài đặt → **Discord**: dán URL webhook vào ô
- Bật **Gửi thông báo Discord** ✅
- Chọn sự kiện cần báo: `auto_rejoin` (tự rejoin), `rejoin` (rejoin tay), `offline` (acc rớt)
- Bấm **Lưu**, rồi bấm **Gửi thử** → Discord hiện tin nhắn màu xanh = OK!

**8.3. Thời gian gửi ảnh:**
- Khi acc bị disconnect, agent chờ **6–8 giây** (ngẫu nhiên trong khoảng) rồi mới chụp màn hình + gửi Discord — để game kịp load ra cảnh bị rớt/kick.
- **MỌI thông báo Discord đều có ảnh màn hình thật trong game** (kể cả "Thiết bị quá tải"): nếu chưa có ảnh mới, server tự bảo agent chụp ngay rồi mới gửi tin (đợi tối đa 30s, quá hạn thì gửi tin không ảnh).
- Muốn đổi: sửa trong `config.json` của agent:
  - `"screenshot_delay": "6-8"` — mặc định, ngẫu nhiên 6–8 giây
  - `"screenshot_delay": "3"` — cố định 3 giây
  - `"screenshot_delay": "0"` — chụp ngay lập tức

**8.4. Bật chụp màn hình** (trong config.json của agent):
```json
"screenshot_on_event": true
```

### Bước 9 — Chạy nền để không bị tắt khi tắt màn hình

Termux mặc định bị Android ngủ khi tắt màn hình. Làm đủ 3 thứ dưới đây:

**1. Giữ Termux luôn hoạt động** — trong Termux gõ:
```bash
termux-wake-lock
```

**2. Chặn tối ưu pin:** Cài đặt Android → Ứng dụng → Termux → Pin → chọn **Không hạn chế / Cho phép chạy nền**.

**3. Chạy 2 tiến trình bằng nohup** (thay cho việc để 2 tab mở):

Tắt 2 tab cũ (Ctrl+C trong từng tab), rồi mở 1 tab mới gõ:
```bash
cd ~/rejoin-manager && nohup python3 server.py > dash.log 2>&1 &
cd ~/rejoin-agent && nohup python3 agent.py --config config.json > agent.log 2>&1 &
termux-wake-lock
```

Giờ tắt cả Termux về nhà vẫn chạy. Xem log khi cần:
```bash
tail -f ~/rejoin-manager/dash.log
tail -f ~/rejoin-agent/agent.log
```

**4. (Nâng cao) Tự khởi động khi bật máy** — cài **Termux:Boot** (APK trên GitHub releases, hoặc chạy `python3 install_apps.py --install --apps termux-boot` trong Termux), sau đó tạo file trong `~/.termux/boot/` chứa 3 dòng nohup ở trên.

---

## PHẦN B — Dashboard chạy ở PC/VPS, agent chạy trên cloud phone (qua Termux luôn, KHÔNG cần ADB)

Cách này dùng khi acc chơi trên cloud phone nhưng muốn dashboard ở chỗ khác (mở bằng PC cho thoải mái).

1. **PC/VPS:** tải rejoin.zip, giải nén, vào `rejoin-manager`, chạy `python3 server.py`. Mở `http://IP-máy:8787`.
2. **Cloud phone:** làm đúng **Phần A bước 1–3** (cài Termux + Python + copy file), nhưng chỉ cần thư mục `rejoin-agent`.
3. Sửa `config.json` của agent, dòng `"dashboard"` trỏ về PC/VPS:
```json
"dashboard": "http://192.168.1.50:8787"
```
   (thay bằng IP thật của PC/VPS; nếu VPS thì dùng IP công khai. 2 máy phải cùng mạng hoặc mở port 8787 trên VPS)
4. Chạy agent như Phần A bước 5.

> Nhiều cloud phone? Mỗi máy sửa dòng `"device"` thành tên khác nhau: `redfinger-01`, `redfinger-02`... để dashboard phân biệt.

**Chế độ ADB (nâng cao):** nếu PC/VPS kết nối được cloud phone bằng `adb connect ip:port` (Redfinger hỗ trợ), thì agent chạy ngay trên PC (`mode: "adb"`, điền `adb_serial`) — dùng file `config.example.json` làm mẫu. Cách này agent điều khiển máy từ xa, không cần cài gì trên cloud phone, nhưng bắt buộc ADB hoạt động. Người mới nên dùng cách Termux ở trên.

---

## PHẦN C — Dashboard có gì & dùng nút nào

### Khu danh sách tài khoản
Mỗi acc hiện 1 thẻ với trạng thái màu:

| Trạng thái | Ý nghĩa |
|---|---|
| 🟢 **ONLINE** | Acc đang trong game, UDP bình thường |
| 🔴 **OFFLINE** | Acc bị disconnect / chưa vào game |
| 🟡 **REJOINING** | Đang được mở lại game (tự động hoặc tay) |

### Nút trên từng thẻ acc
- **Rejoin** — mở lại game acc đó ngay lập tức
- **Xoá** — bỏ acc khỏi danh sách theo dõi
- Bấm vào thẻ → hiện chi tiết: lý do rớt (disconnect/kick/văng), lần cuối online...

### Nút chung
- **Rejoin tất cả** — rejoin mọi acc đang offline
- **Thêm tài khoản** — thêm acc mới (nhập tên + place_id). Acc thêm ở đây cần agent của máy tương ứng biết đến nó qua config.json (agent gửi heartbeat mỗi 10s nên sẽ tự khớp)

### Khu thống kê & phần cứng
Mỗi máy hiện: **RAM** (đã dùng/tổng), **CPU** (%, số lõi, nhiệt độ, xung nhịp), **GPU** (tên, %, nhiệt độ) — dữ liệu agent gửi mỗi 10s. CPU/RAM/GPU vượt 90% → dashboard gạch đỏ + (nếu bật Discord) báo sự kiện `device_hot`.

### Khu nhật ký
Dòng nào cũng có thời gian: acc X bị kick lúc Y, tự rejoin lúc Z... Khi acc bị disconnect mà Discord chưa nhận được tin → xem nhật ký là biết ngay lý do.

---

## PHẦN C2 — Đăng nhập web (bảo mật khi mở ra internet)

Web **bắt buộc đăng nhập** mới vào được. Lần đầu chạy, tool tự tạo:

> Tài khoản: **admin** — Mật khẩu: **admin**

**Đăng nhập xong nhớ đổi mật khẩu ngay** (Cài đặt → khu **Tài khoản đăng nhập web** → Đổi mật khẩu).

### Tạo thêm tài khoản để người khác cùng xem

1. Cài đặt → **Tài khoản đăng nhập web**
2. Điền tên đăng nhập + mật khẩu (từ 4 ký tự) → **+ Tạo tài khoản**
3. Gửi tài khoản đó cho người kia — họ mở cùng link web, đăng nhập là xem/điều khiển được

Xoá tài khoản: nút **Xoá** cạnh từng người (luôn giữ lại ít nhất 1 tài khoản).
Đổi mật khẩu: nút **Đổi mật khẩu** → đổi xong người đó phải đăng nhập lại.

### Quy tắc đăng nhập

| | |
|---|---|
| Ai không đăng nhập | chỉ thấy trang Đăng nhập, không đọc được số liệu nào |
| Đăng nhập giữ được | **30 ngày**, sau đó phải đăng nhập lại |
| Trang đăng nhập có ô **"Ghi nhớ tài khoản"** | tick vào → máy đó tự điền sẵn tên tài khoản cho lần sau |
| Agent (máy treo acc) | KHÔNG cần đăng nhập — vẫn gửi heartbeat bình thường |
| Nhiều người cùng lúc | được — mỗi người đăng nhập riêng, không cản nhau |

### ⭐ LƯU TK MÃI MÃI — không sợ Render restart reset (nên làm!)

Render free reset database mỗi lần restart → mật khẩu về admin/admin. Giải pháp: **đặt tài khoản vào biến môi trường của Render** — biến này sống sót qua mọi lần restart, server tự khôi phục tài khoản từ nó khi bật dậy:

1. Vào **dashboard.render.com** → chọn service `rejoin-manager`
2. Tab **Environment** → **Add Environment Variable** → thêm 2 dòng:
   - Key: `REJOIN_ADMIN_USER` — Value: tên đăng nhập ní muốn (vd `congboy`)
   - Key: `REJOIN_ADMIN_PASS` — Value: mật khẩu ní muốn (vd `matkhau123`)
3. Bấm **Save Changes** → Render tự restart lại web (~1 phút)
4. Xong! Từ giờ đăng nhập bằng `congboy / matkhau123` **mãi mãi**, Render restart bao nhiêu lần tk vẫn còn. Muốn đổi tk/mật khẩu → đổi Value ở đây rồi Save.

### Đăng nhập từ máy ngoài

Mở link web (đã làm ở Phần G/H) → hiện trang Đăng nhập → điền tài khoản → vào dashboard. Giao diện y hệt localhost, chỉ thêm bước đăng nhập.

> Mật khẩu được băm PBKDF2 (không lưu chữ thường), cookie có HttpOnly. Nếu quên mật khẩu admin: xoá file `rejoin.db` (hoặc table `users`) rồi khởi động lại server → tool tạo lại admin/admin.

---

## PHẦN D — place_id lấy ở đâu

1. Mở roblox.com trên trình duyệt (máy nào cũng được)
2. Vào trang game ní muốn treo, nhìn thanh địa chỉ:
```
https://www.roblox.com/games/1099835739059298961/Grow-a-Garden
                                └──────┬──────┘
                              đây chính là place_id
```
3. Copy dãy số đó vào `place_id` trong config / ô thêm acc trên dashboard.

Ví dụ game phổ biến: Grow a Garden = `1099835739059298961`. Game khác thì lấy số trong URL của game đó.

---

## PHẦN E — Các lệnh agent hữu ích

Chạy trong thư mục `rejoin-agent`:

| Lệnh | Làm gì |
|---|---|
| `python3 agent.py --config config.json` | Chạy agent bình thường (chế độ chính) |
| `python3 agent.py --check` | Kiểm tra quyền đọc các file cần thiết (UDP, RAM, CPU, GPU, screencap) |
| `python3 agent.py --diagnose` | Chẩn đoán máy: Roblox có đang mở không, UDP bao nhiêu, kết luận đang in-game hay bị kick |
| `python3 agent.py --stats` | In RAM/CPU/GPU hiện tại rồi thoát |
| `python3 agent.py --once` | Chạy đúng 1 vòng heartbeat rồi thoát (hay dùng để test) |
| `sh agent.sh` | Bản shell không cần Python (giàu chức năng hơn nhưng đủ dùng) |
| `python3 install_apps.py --list` | Xem danh sách app tool hỗ trợ cài |
| `python3 install_apps.py --check` | Kiểm tra máy đã có app gì |
| `python3 install_apps.py --install --apps termux-boot -y` | Cài app cụ thể (trong Termux) |

**Khi nghi ngờ acc bị kick mà tool không rejoin → chạy `--diagnose` ngay**, nó sẽ nói rõ: Roblox có mở không, UDP đang bao nhiêu gói/giây, kết luận là `in_game / kicked / app_closed / unknown`.

---

## PHẦN F — Xử lý sự cố (FAQ)

**1. Agent chạy nhưng dashboard không hiện máy?**
- Sai `dashboard` URL trong config.json → sửa lại, phải đúng `http://IP:8787`
- Dashboard chưa chạy → mở tab 1 chạy `python3 server.py`, hoặc `tail dash.log`
- PC và điện thoại khác mạng → 2 máy phải cùng WiFi, hoặc VPS phải mở port 8787

**1b. Web hiện trang Đăng nhập dù chưa từng đặt mật khẩu?**
- Bình thường: lần đầu tài khoản là `admin` / `admin` → đăng nhập rồi đổi mật khẩu
- Quên mật khẩu: xoá file `rejoin.db` rồi chạy lại `python3 server.py` → tạo lại admin/admin (danh sách acc tự phục hồi nhờ agent gửi lại)

**2. Acc bị kick mà không tự rejoin?**
- Chưa bật "Tự động rejoin" trong dashboard → bật rồi Lưu
- Chạy `python3 agent.py --diagnose` xem UDP. Nếu máy điện thoại thật bị nhiễu UDP từ app khác → tăng `udp_threshold` lên `10` hoặc `15` trong config.json
- Nếu `--diagnose` ra `unknown` → máy không đọc được UDP, kiểm tra `python3 agent.py --check`

**3. Acc online mà bị rejoin oan?** (hiếm)
- `udp_threshold` đang đặt quá cao → giảm về 5
- Điện thoại thật đang có app khác tải dữ liệu giật UDP về 0 → tăng `grace_seconds` lên 20 (thời gian chờ xác nhận trước khi kết luận rớt)

**4. Không chụp được màn hình?**
- Cloud phone/máy bị chặn `screencap` → chạy `python3 agent.py --check` xem dòng "screencap" có OK không
- Android 13+ một số máy cần cấp quyền "Hiển thị trên ứng dụng khác" cho Termux

**5. Discord không nhận tin?**
- URL webhook dán sai → copy lại từ Discord
- Bấm **Gửi thử** trong dashboard xem có tin không; không có → xem `dash.log`
- Ảnh có gửi nhưng không thấy → kiểm tra `"screenshot_on_event": true` trong config.json agent

**6. Termux tự tắt khi tắt màn hình?**
- Quên `termux-wake-lock` → gõ lại
- Chưa tắt tối ưu pin cho Termux → Phần A bước 9
- Một số cloud phone giết app nền rất mạnh → bật "Khoá ứng dụng" / ghim Termux trong màn hình đa nhiệm

**7. Đổi acc/game trong config rồi nhưng dashboard không đổi?**
- Phải **restart agent**: Ctrl+C (hoặc `pkill -f agent.py`) rồi chạy lại

**8. Muốn treo nhiều acc?**
- Mỗi acc 1 cloud phone riêng, mỗi máy 1 agent với `device` và `accounts` riêng, tất cả trỏ cùng 1 dashboard.

---

## PHẦN G — Đưa web lên internet (không còn localhost:8787)

### Cần biết trước

Dashboard hỗ trợ sẵn **nhiều máy / nhiều acc cùng dùng 1 web**: mỗi agent đặt tên `device` khác nhau rồi cùng trỏ về 1 địa chỉ dashboard là tự gộp lại. Vấn đề chỉ là **địa chỉ đó phải truy cập được từ các máy khác**:

- `localhost:8787` → chỉ máy đang chạy dashboard mới thấy
- `http://192.168.1.x:8787` → thấy trong cùng WiFi nhà
- Muốn truy cập từ **bất cứ đâu** (cloud phone 4G, bạn bè...) → phải làm 1 trong 3 cách dưới.

> ⚠️ Dashboard KHÔNG có đăng nhập (theo đúng yêu cầu) → ai có link là ai đó điều khiển được. Khi lên internet: **giữ link riêng tư**, đặt URL khó đoán nếu dùng tunnel.

### Cách G1 — Thuê VPS (khuyên dùng — ổn định, IP cố định, chạy 24/24)

1. Thuê 1 VPS rẻ (các nhà cung cấp VN: Vietnix, TinoHost, VNDATA... khoảng 50–100k/tháng, cấu hình 1 CPU / 1GB RAM là dư). Chọn hệ điều hành **Ubuntu 22.04**.
2. Nhà cung cấp gửi cho ní **IP công khai** (vd `103.1.2.3`) và mật khẩu root.
3. Từ máy tính, đăng nhập VPS:
```bash
ssh root@103.1.2.3
```
4. Cài Python (Ubuntu thường có sẵn) và đưa file lên:
```bash
python3 --version
# tạo file rejoin.zip như ở Phần A bước 3, rồi từ MÁY CỦA NÍ gõ:
# scp rejoin.zip root@103.1.2.3:/root/
unzip rejoin.zip
```
5. Mở port 8787:
```bash
ufw allow 8787
```
   (một số nhà cung cấp còn có tường lửa ở trang quản lý — mở thêm port 8787 ở đó)
6. Chạy dashboard nền:
```bash
cd /root/rejoin-manager
nohup python3 server.py > dash.log 2>&1 &
```
7. Giờ web chạy ở **http://103.1.2.3:8787** — mở từ đâu cũng được. Trong config của các agent trên cloud phone:
```json
"dashboard": "http://103.1.2.3:8787"
```

Muốn chạy lại sau khi VPS khởi động: dùng crontab `@reboot` hoặc tự tạo service systemd:
```bash
crontab -e
# thêm dòng:
@reboot cd /root/rejoin-manager && nohup python3 server.py > dash.log 2>&1 &
```

### Cách G2 — Có domain đẹp (rejoin.tenmien.com)

Khi đã có VPS (Cách G1) nhưng muốn địa chỉ đẹp, dễ nhớ, có HTTPS:

1. Mua domain (~200k/năm, Namecheap/Cloudflare/Porkbun) hoặc dùng subdomain miễn phí (duckdns.org).
2. Đưa domain vào **Cloudflare** (gói miễn phí) → tạo bản ghi A trỏ về IP VPS, bật proxy (mây vàng).
3. Trên Cloudflare: Network → bật **Proxy** port 8787 (hoặc trong Rules đặt Origin Rules đổi port).
4. Giờ truy cập `http://rejoin.tenmien.com` — không cần gõ port nữa.

Hoặc cách khỏi mở port hẳn: cài `cloudflared` trên VPS, tạo **named tunnel** nối thẳng tới `http://localhost:8787` — domain của ní có HTTPS mà VPS không mở bất kỳ port nào.

### Cách G3 — Miễn phí, không VPS: tunnel từ máy nhà / Termux

Không thuê VPS thì chạy dashboard ở nhà (PC hoặc chính Termux) rồi mở "đường hầm" ra internet:

**Bằng cloudflared (không cần tài khoản):**
1. Máy nhà chạy dashboard: `python3 server.py` (port 8787)
2. Tải `cloudflared` (github.com/cloudflare/cloudflared/releases) rồi chạy:
```bash
cloudflared tunnel --url http://localhost:8787
```
3. Nó in ra 1 link kiểu `https://abc-xyz-123.trycloudflare.com` → đó là web của ní, mở từ đâu cũng được.

> ⚠️ Đã kiểm tra 12/2026: **playit.gg hết dùng được cho việc này** — gói free không còn cho tạo tunnel TCP thường nữa (chỉ còn preset game). Đừng mất công cài app playit cho dashboard.

### Chọn cách nào?

| | G1 — VPS | G2 — + domain | G3 — tunnel free |
|---|---|---|---|
| Chi phí | 50–100k/tháng | thêm ~200k/năm | 0đ |
| IP cố định | ✅ | ✅ (domain) | ❌ đổi mỗi lần chạy |
| Chạy 24/24 | ✅ | ✅ | ❌ máy nhà phải bật |
| Độ khó | dễ | trung bình | dễ nhất |
| Phù hợp | treo acc nghiêm túc | cho nhiều người dùng chung | dùng thử |

---

## PHẦN H — Host web MIỄN PHÍ (không cần VPS)

Mục này trả lời câu hỏi: "Có web nào tạo free không?" — có, 4 cách dưới, chọn theo nhu cầu.

> ⚠️ **KHÔNG dùng được:** GitHub Pages, Vercel, Netlify, Firebase Hosting, Blogger... — các web này chỉ host **web tĩnh** (HTML/CSS/JS), không chạy được Python backend, không nhận được heartbeat của agent. Đừng mất công thử.

> `server.py` đã hỗ trợ sẵn: tự đọc port do host cấp (biến môi trường `PORT`/`REJOIN_PORT`) → không cần sửa gì khi deploy lên Render hay VPS khác port.

### H1 — ngrok: địa chỉ CỐ ĐỊNH miễn phí (dễ nhất, khuyên dùng)

Dashboard vẫn chạy ở máy nhà/Termux của ní, ngrok mở đường hầm ra internet với **tên miền cố định** (miễn phí 1 domain).

1. Vào **ngrok.com** → đăng ký miễn phí → vào dashboard copy **authtoken**.
2. Cài ngrok vào Termux (hoặc PC):
```bash
cd ~
wget https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-linux-arm64.tgz
tar xzf ngrok-v3-stable-linux-arm64.tgz
./ngrok config add-authtoken TOKEN_CUA_NI
```
3. Vào trang dashboard ngrok → mục **Domains** → bấm claim 1 domain cố định miễn phí, ví dụ `rejoin-cua-ni.ngrok-free.app`. (Gói free được cấp đúng **1 domain cố định**, không đổi.)
4. Chạy dashboard (tab 1) + mở tunnel (tab 2):
```bash
cd ~/rejoin-manager && python3 server.py          # tab 1
cd ~ && ./ngrok http 8787 --url=rejoin-cua-ni.ngrok-free.app      # tab 2
```
   (gói free 2026 **bắt buộc có `--url=`** trỏ vào domain đã claim, không có là báo lỗi)
5. Xong! Web của ní giờ là **https://rejoin-cua-ni.ngrok-free.app** — không đổi, mở từ đâu cũng được.

**⚠️ QUAN TRỌNG — giới hạn free ngrok (đã kiểm tra 12/2026):** gói free chỉ có **20.000 HTTP request/tháng**. Agent heartbeat mỗi 10 giây = ~26.000 request/tháng → **quá hạn chỉ sau ~2 ngày** nếu đi qua tunnel! Vì vậy:

- **Agent PHẢI nối thẳng** vào dashboard theo kiểu trong nhà: `"dashboard": "http://127.0.0.1:8787"` (dashboard cùng máy) hoặc `http://192.168.1.x:8787` (khác máy cùng WiFi) — **KHÔNG dùng link ngrok trong config agent**
- Link ngrok **chỉ dành cho người xem web từ ngoài** (mở tab, xem xong đóng — đừng để tab mở cả ngày)
- Làm đúng 2 điều trên → 20.000 request/tháng dùng thoải mái

Lần đầu mở web bằng trình duyệt hiện 1 trang cảnh báo → bấm **Visit Site** là vào. Agent (Python) không bị chặn.

### H2 — cloudflared: link miễn phí không cần tài khoản (thay cho playit)

> ⚠️ Đã kiểm tra 12/2026: **playit.gg hết dùng được free cho web** — gói free không còn tunnel TCP thường (chỉ còn preset game, gói thường cần Premium $5/tháng). Bỏ phương án này, dùng cloudflared:

1. Máy chạy dashboard (PC/Termux) tải `cloudflared`:
```bash
cd ~
wget https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-arm64 -O cloudflared
chmod +x cloudflared
./cloudflared tunnel --url http://localhost:8787
```
2. Nó in ra link kiểu `https://abc-xyz-123.trycloudflare.com` → mở từ đâu cũng được, **không cần đăng ký gì, không trang cảnh báo**.
3. Nhược: link **đổi mỗi lần chạy lại** → chỉ dùng để xem từ xa, agent vẫn nối trực tiếp như H1.

### H3 — Render.com: web chạy trên cloud của người ta (không cần máy riêng bật)

Render free cho chạy 1 web service Python miễn phí. Đây là cách duy nhất **không cần máy nhà/cloud phone luôn bật**.

**Chuẩn bị 1 lần: gói file deploy**
- Dùng file **render-deploy.zip** (có trong hội thoại) — chỉ chứa phần dashboard: `server.py`, `notify.py`, `requirements.txt`, thư mục `static/`
- Giải nén ra máy tính, để sẵn

**Bước 1 — Đưa code lên GitHub (miễn phí):**
1. Tạo tài khoản GitHub: **https://github.com/signup** (chỉ cần email)
2. Vào **https://github.com/new** tạo repo mới:
   - Repository name: `rejoin-manager`
   - Chọn **Private** ✓
   - Bấm **Create repository**
3. Ở trang repo vừa tạo, bấm **"uploading an existing file"** (hoặc Add file → Upload files)
4. Kéo thả **tất cả file trong render-deploy** vào (server.py, notify.py, requirements.txt và cả thư mục static)
5. Bấm **Commit changes** → xong, code đã trên GitHub

**Bước 2 — Tạo web trên Render (miễn phí):**
1. Vào **https://dashboard.render.com** → bấm **Get started** → chọn **Sign in with GitHub** (đăng nhập bằng GitHub là nhanh nhất, không cần thẻ)
2. Sau khi vào dashboard: bấm **New +** → chọn **Web Service**
3. Nếu hỏi kết nối: chọn **GitHub** → cấp quyền → chọn repo `rejoin-manager`
4. Điền cấu hình:
   - **Language/Runtime**: `Python 3`
   - **Branch**: `main`
   - **Build Command**: `echo ok`   (xoá nội dung mặc định đi, gõ vào thế này)
   - **Start Command**: `python3 server.py`
   - **Instance Type**: `Free`
5. Bấm **Create Web Service** → chờ 1–2 phút nó build

**Bước 3 — Lấy link và dùng:**
- Khi hiện "Live" màu xanh → Render cấp URL dạng:
  `https://rejoin-manager-abcd.onrender.com`
- Mở URL → trang **Đăng nhập** hiện ra → `admin` / `admin` → **đổi mật khẩu ngay**
- Trên cloud phone, sửa `config.json` của agent:
```json
"dashboard": "https://rejoin-manager-abcd.onrender.com"
```
- Restart agent → acc hiện lên web từ bất cứ đâu

**4 điều cần biết với Render free (đã kiểm tra 12/2026):**
- Instance ngủ sau ~15 phút không có ai truy cập — **nhưng agent heartbeat mỗi 10 giây là traffic vào, sẽ giữ nó thức** (và request đầu sau khi ngủ chậm vài chục giây để khởi động lại).
- Mỗi tháng được **750 giờ chạy miễn phí** — 1 web chạy 24/24 tốn ~744 giờ → vừa đủ cho **1 dịch vụ**, làm 2 services là hết quota giữa tháng.
- Ổ đĩa **không bền**: mỗi lần Render restart/deploy là database xóa trắng → **settings (webhook Discord, bật auto rejoin) phải lưu lại**; danh sách acc tự phục hồi nhờ agent heartbeat.
- Sau lần đầu đặt mật khẩu: nếu thấy bị hỏi lại admin/admin nghĩa là Render vừa restart → đặt lại mật khẩu mới + nhập lại webhook Discord.

**Sửa code / cập nhật sau này:** vào repo GitHub → upload đè file mới → Commit → Render tự deploy lại (1–2 phút).

### H4 — Oracle Cloud Always Free: VPS thật, miễn phí TRỌN ĐỜI

Oracle cho thuê miễn phí vĩnh viễn (không phải 12 tháng). Cập nhật 2026: ARM giảm còn **2 CPU / 12GB RAM** (trước là 4/24), cộng thêm 2 VM AMD mini. Cách làm y hệt **Phần G1**. Điểm cần biết: đăng ký phải **thẻ tín dụng để xác minh** (đúng thì không trừ tiền), đăng ký từ VN hơi khó, và VM chạy quá im lặng (CPU < 20% suốt 7 ngày) có thể bị Oracle thu hồi — nếu bị thì vào console bật lại. Chấp nhận rủi ro thì đây là phương án free mạnh nhất.

### Chọn nhanh

| | H1 ngrok | H2 cloudflared | H3 Render | H4 Oracle |
|---|---|---|---|---|
| Giá | 0đ | 0đ | 0đ | 0đ (cần thẻ) |
| Địa chỉ cố định | ✅ | ❌ đổi mỗi lần chạy | ✅ | ✅ (IP VPS) |
| Cần máy nhà bật | ✅ | ✅ | ❌ | ❌ |
| Settings giữ nguyên | ✅ | ✅ | ❌ (đĩa tạm) | ✅ |
| Hạn mức | 20k req/tháng | không hạn chế rõ | 750 giờ/tháng | thu hồi nếu im lặng |
| Độ khó | dễ | dễ nhất | cần biết GitHub | trung bình |

Gợi ý: dùng thử/xem từ xa → **H1** hoặc **H2**; muốn không cần máy nhà → **H3**; muốn mạnh + bền + free thật → **H4**; nghiêm túc + đơn giản nhất → VPS rẻ theo **G1** (~50–100k/tháng).

---

## TÓM TẮT NHANH (đã cài xong, chỉ cần nhớ mấy dòng này)

```bash
# Mỗi lần bật lại máy / Termux:
cd ~/rejoin-manager && nohup python3 server.py > dash.log 2>&1 &
cd ~/rejoin-agent && nohup python3 agent.py --config config.json > agent.log 2>&1 &
termux-wake-lock

# Mở dashboard:
# Chrome -> http://localhost:8787  (hoặc http://IP-PC:8787 nếu dashboard ở PC)
# Dang nhap lan dau: admin / admin  -> doi mat khau ngay trong Cai dat

# Khi nghi ngờ:
python3 agent.py --diagnose
```
