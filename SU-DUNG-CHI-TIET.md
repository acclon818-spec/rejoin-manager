# CẨM NANG SỬ DỤNG — REJOIN MANAGER (chi tiết từng nút, từng tình huống)

> Đây là tài liệu **SỬ DỤNG** (đã cài xong rồi). Cài đặt xem `HUONG-DAN-SU-DUNG.md`.
> Web của ní: `https://rejoin-manager.onrender.com` — đăng nhập bằng tài khoản đã tạo.

---

# 1. MÀN HÌNH WEB — TỪNG KHU LÀ GÌ

## 1.1 Thanh trên cùng

| Chỗ | Ý nghĩa |
|---|---|
| 🟢 **trực tiếp** | Chấm xanh nhấp nháy = web đang hoạt động bình thường. Chấm xám + "mất kết nối" = web không gọi được server (hiếm — thường là Render đang ngủ dậy, đợi ~1 phút) |
| 👤 **tên ní** | Người đang đăng nhập |
| **Thoát** | Đăng xuất — quay về trang đăng nhập |

## 1.2 Thẻ thống kê (5 thẻ trên cùng)

| Thẻ | Đếm gì |
|---|---|
| **Tổng tài khoản** | Số acc đang được theo dõi trên web |
| **Đang treo** 🟢 | Acc đang online trong game |
| **Rớt mạng** 🔴 | Acc đang offline (rớt / chưa vào game) |
| **Đang rejoin** 🟡 | Acc đang được mở lại game (lệnh đã gửi, game đang load) |
| **Rejoin hôm nay** | Tổng số lần rejoin đã thực hiện trong ngày — số này nhiều = mạng/server hay rớt |

Các thẻ tự cập nhật mỗi ~4 giây, không cần bấm F5.

## 1.3 Khu "Tự động rejoin" (công tắc xanh)

| Điều khiển | Làm gì |
|---|---|
| Công tắc **Tự động rejoin** | BẬT = acc rớt là tự mở lại game. TẮT = chỉ rejoin khi bấm tay. Muốn nghỉ treo hết thì tắt cái này |
| **Nghỉ giữa 2 lần** (giây) | Sau khi rejoin 1 acc, acc đó phải nghỉ ít nhất số giây này mới được rejoin tiếp (mặc định 60). Tránh rejoin-loan-rejoin-lặp khi server chết |
| **Lưu** | Áp dụng. Sau bấm, hiện "✓ đã lưu" |
| Ghi chú xanh | ⟳ Chỉ rejoin khi phát hiện **disconnect thật** — không rejoin theo hẹn giờ. Nhớ: công tắc này BẬT hoài cũng không gây rejoin oan |

⚠️ **Lưu ý quan trọng:** công tắc toàn cục này còn phải cộng với công tắc **"Tự động" trên từng dòng acc** (mục 1.7). Cả hai cùng BẬT thì acc mới được tự rejoin.

## 1.4 Khu "Thông báo Discord"

| Điều khiển | Làm gì |
|---|---|
| Công tắc **Thông báo Discord** | Bật = web đẩy tin nhắn vào kênh Discord qua webhook |
| **Webhook** | URL dạng `https://discord.com/api/webhooks/...` (lấy ở Discord: kênh → ⚙ Cài đặt kênh → Tích hợp → Tạo webhook → Copy URL webhook) |
| **Gửi thử** | Gửi 1 tin thử (kèm ảnh card màu) — Discord hiện tin = cấu hình đúng |
| **Lưu** | Lưu webhook + các lựa chọn bên dưới |
| Hàng **Sự kiện** | Tích chọn sự kiện nào thì Discord báo sự kiện đó: `Tự động rejoin` / `Rejoin tay` / `Mất kết nối` / `Online lại` / `Quá tải` |
| **Ngưỡng quá tải** % | CPU/RAM/GPU vượt mức này (mặc định 90) → báo sự kiện Quá tải |
| **Nghỉ giữa 2 lần báo** (giây) | Tránh spam Discord cùng 1 sự kiện (mặc định 60) |

**Tin nhắn Discord có gì:** tiêu đề sự kiện màu riêng, mô tả (tên acc, thiết bị, lần rejoin...), và **ảnh chụp màn hình máy** lúc acc rớt (nếu agent bật `screenshot_on_event`).

## 1.5 Khu "Tài khoản đăng nhập web"

Quản lý ai được vào web:

- Danh sách người hiện có, mỗi người 2 nút:
  - **Đổi mật khẩu** — nhập mật khẩu mới (≥ 4 ký tự). Đổi xong người đó bị đăng xuất, phải đăng nhập lại
  - **Xoá** — xoá người đó (luôn giữ ít nhất 1 tài khoản, web từ chối xoá người cuối)
- Ô **Tên đăng nhập mới + Mật khẩu** → **+ Tạo tài khoản**: tạo acc cho người khác cùng xem/điều khiển

## 1.6 Thanh công cụ (trên bảng acc)

| Chỗ | Làm gì |
|---|---|
| 🔍 **Tìm** | Lọc theo tên acc, place ID, tên thiết bị, ghi chú — gõ vài chữ là bảng thu gọn lại |
| **⟳ Rejoin tất cả acc rớt mạng** | Gửi lệnh rejoin cho MỌI acc đang 🔴 (sẽ hỏi lại trước khi gửi) |
| **+ Thêm tài khoản** | Mở modal thêm acc mới (mục 1.8) |

## 1.7 Bảng tài khoản (khu chính)

Mỗi acc 1 dòng, 8 cột:

| Cột | Đọc thế nào |
|---|---|
| **Tài khoản** | Tên + ghi chú (dòng phụ) |
| **Place ID** | ID game đang treo. Dấu "—" = chưa có place ID → acc này KHÔNG rejoin được (nút Rejoin cũng mờ đi) |
| **Thiết bị** | Máy ảo nào đang canh acc này (khớp `device` trong config agent) |
| **Trạng thái** | Nhãn màu: **Đang treo** 🟢 / **Rớt mạng** 🔴 / **Đang rejoin** 🟡 |
| **Lần cuối** | Báo heartbeat lần gần nhất ("vừa xong", "12 giây trước"...). Acc sống thì luôn < 1 phút |
| **Rejoin** (số) | Tổng số lần acc này đã bị rejoin — số lớn bất thường = game/server hay văng |
| **Tự động** | Công tắc riêng từng acc: `Bật` xanh = acc này tham gia tự rejoin; `Tắt` = không bao giờ tự rejoin dù công tắc toàn cục bật. Muốn treo acc này "thường thường hơn" (acc chính) → tắt nó |
| **Thao tác** | 3 nút: **⟳ Rejoin** (gửi lệnh mở lại game ngay) · **Sửa** (mở modal đổi thông tin) · **Xoá** (bỏ khỏi danh sách theo dõi) |

## 1.8 Modal thêm/sửa tài khoản

| Ô | Điền gì |
|---|---|
| **Tên tài khoản Roblox** * | Bắt buộc. Tên hiển thị trong web, đặt tự do (vd `acc_garden_01`) |
| **Tên hiển thị** | Ghi chú phụ (vd "garden - acc chính") |
| **Place ID** | Số trong URL game `roblox.com/games/`**`1099835739059298961`**`/...` — KHÔNG có số này thì không rejoin được |
| **Job ID (server)** | Để trống = vào server bất kỳ. Điền ID server cụ thể nếu muốn quay đúng server cũ |
| **Thiết bị** | Tên máy ảo canh acc này (vd `may-ao-01` — phải trùng `device` trong config của agent máy đó) |

**Lưu ý đồng bộ với agent:** acc thêm trên web chỉ được agent máy tương ứng "nhận nuôi" khi config của agent cũng có acc đó. Cách vận hành chuẩn: **thêm acc bằng menu trên máy ảo (menu.py → 6) và thêm trên web cho khớp tên** — web quản lý, agent canh.

## 1.9 Modal khi bấm ⟳ Rejoin

Sau khi xác nhận, hiện 1 popup:

- Dòng chữ: "Lệnh rejoin ... đã được gửi tới agent" → agent sẽ nhận lệnh trong nhịp heartbeat kế (tối đa ~10 giây) và tự mở game
- **Mở bằng ứng dụng Roblox (điện thoại)** — link `roblox://...`: bấm khi NGỒI TRÊN CHÍNH máy đó (mở game bằng tay, không cần agent)
- **Mở bằng trình duyệt** — link roblox.com/games/...: mở trang game, vào nút Play

→ Modal này cho 2 cách: để agent tự mở (bấm xong đợi), hoặc tự tay mở ngay lúc đó.

## 1.10 Khu "Thiết bị" — RAM / CPU / GPU

Mỗi máy ảo đang chạy agent hiện 1 thẻ:

| Dòng | Đọc gì |
|---|---|
| Tên máy + nhãn | **đang chạy** 🟢 / **mất kết nối** 🔴 (agent > 45 giây không báo) |
| **CPU** | % dùng + xung nhịp MHz + số nhân. Treo AFK normally < 30% |
| **RAM** | Đã dùng / tổng (GB). Roblox ăn ~1–2GB; máy 4GB thường treo ổn |
| **GPU** | Tên chip (Adreno/Mali...) + % load + nhiệt độ nếu đọc được |
| Chân thẻ | 🌡 nhiệt độ · 🔋 pin (máy thật) · lần báo cuối |

Thanh % đổi màu: xanh (thoải mái) → vàng (cao) → đỏ (quá tải, vượt ngưỡng 90% sẽ báo Discord nếu tích sự kiện Quá tải).

**Khi nào quan tâm:** RAM > 85% đứng lâu → máy ảo sắp đột tử, restart máy ảo; CPU > 90% lâu → máy yếu/đang load game; nhiệt độ > 50°C trên máy thật → kiểm tra sạc/quạt.

## 1.11 Nhật ký (cuối trang)

Mỗi dòng 1 sự kiện, có thời gian:

| Loại dòng | Nghĩa |
|---|---|
| `Tự động rejoin acc1 (disconnect)` | Hệ thống tự mở lại game cho acc1 vì phát hiện rớt thật |
| `Rejoin acc1 (bấm tay)` | Ai đó bấm nút rejoin |
| `acc1 bị kick / server đóng` | Agent kết luận app còn mở nhưng đã bị đẩy khỏi game |
| `acc1 rớt mạng` / `app đóng` | Mất kết nối mạng / app bị tắt hẳn |
| `acc1 online lại` | Quay lại game thành công |
| `Thiết bị quá tải` | CPU/RAM/GPU vượt ngưỡng |

Web không lưu log vĩnh viễn — đó là lý do Discord có turn on: log Discord giữ được lâu, có ảnh, xem lại được trên điện thoại.

---

# 2. CÁC CON SỐ THỜI GIAN — NHỚ CHO NHANH

| Con số | Ý nghĩa |
|---|---|
| **10 giây** | Agent báo về web 1 lần (heartbeat) |
| **4 giây** | Web tự làm mới số liệu |
| **45 giây** | Agent im lâu hơn thế → máy hiện "mất kết nối" |
| **10 giây** (grace) | Agent đợi chừng này để chắc chắn là rớt thật trước khi kết luận (tránh UDP giật 1 nhịp là gọi là rớt oan) |
| **6–8 giây** | Sau khi kết luận rớt, đợi ngẫu nhiên 6–8s rồi mới chụp màn hình gửi Discord (cho game kịp hiện cảnh rớt) |
| **60 giây** (cooldown) | 1 acc vừa rejoin xong phải nghỉ 60s mới được rejoin tiếp |
| **180 giây** | Sau lệnh rejoin, acc được coi là "Đang rejoin" 🟡 trong tối đa 3 phút rồi mới đánh giá lại |
| **~1 phút** | Web Render ngủ dậy lại nếu không ai truy cập 15 phút (agent chạy 24/24 thì không bao giờ ngủ) |

---

# 3. TRẠNG THÁI ACC — VÌ SAO ĐỎ / VÀNG / XANH

Agent trên máy ảo là người **kết luận** (web chỉ hiển thị + ra lệnh). Agent có 5 nhận định:

| Agent kết luận | Web hiển thị | Rejoin? |
|---|---|---|
| `in_game` — UDP ≥ 5 gói/s, game thật sự chạy | 🟢 Đang treo | Không |
| `kicked` — app còn mở nhưng UDP = 0 (bị kick / server đóng) | 🔴 Rớt mạng | **Có** |
| `app_closed` — không thấy tiến trình Roblox | 🔴 Rớt mạng | **Có** |
| `background` — Roblox không phải app trước (bị app khác đè) | 🟢 (không đụng) | Không — mở lại app trước đã |
| `unknown` — không đọc được UDP | 🟢 | **Không bao giờ** (an toàn là trên hết) |

Chu kỳ khi rớt: 🔴 (rớt, chụp ảnh, Discord) → lệnh rejoin → 🟡 Đang rejoin (game đang mở lại) → 🟢 Đang treo. Nếu 🟡 kéo dài > 3 phút → acc đã vào game thật chưa, xem màn máy ảo.

---

# 4. MENU TRONG TERMUX — TỪNG MỤC

Mở: `cd ~/rejoin-agent` → `python3 menu.py`

```
  ╔══════════════════════════════════════════╗
  ║        REJOIN AGENT — MENU CHINH         ║
  ╠══════════════════════════════════════════╣
  ║  1) Chay agent ngay (cua so nay)         ║
  ║  2) Chay agent NEN (tat Termux van chay) ║
  ║  3) Dung agent nen                       ║
  ║  4) Xem log agent nen (30 dong cuoi)     ║
  ║  5) Tao config moi (hoi tu buoc)         ║
  ║  6) Sua config hien co                   ║
  ║  7) Xem config hien tai                  ║
  ║  8) Kiem tra may (--check)               ║
  ║  9) Chan doan phat hien rot (--diagnose) ║
  ║ 10) Xem RAM / CPU / GPU (--stats)        ║
  ║  0) Thoat                                ║
  ╚══════════════════════════════════════════╝
  Config: may-ao-01 → https://rejoin-manager.onrender.com (1 acc)
  Agent: DANG CHAY NEN (PID 12345)
```

Dòng dưới menu cho biết trạng thái hiện tại — nhìn vào là biết ngay.

| Mục | Khi nào dùng | Chi tiết |
|---|---|---|
| **1** Chạy ngay | Test lần đầu, muốn thấy từng dòng heartbeat in ra màn hình | Ctrl+C để dừng. Dừng xong không tự chay lại |
| **2** Chạy nền | Dùng hằng ngày | Agent vào hậu trường, tự `termux-wake-lock`. Tắt cả cửa sổ Termux vẫn chạy. Log ghi vào `agent.log` |
| **3** Dừng nền | Muốn nghỉ treo / sửa config xong cần chạy lại | Dừng sạch mọi tiến trình agent |
| **4** Xem log | Web không thấy máy / nghi lỗi | Đọc 30 dòng cuối: thấy `heartbeat ok` = sống; thấy traceback = chép gửi tôi |
| **5** Tạo config | Lần đầu, hoặc muốn làm lại từ đầu | Hỏi từng bước, Enter = mặc định. Có kiểm tra dữ liệu (link sai bắt nhập lại, place_id tự lọc số) |
| **6** Sửa config | Đổi game, thêm acc, đổi tên máy | Có menu tài khoản riêng: a) thêm / s) sửa place_id / x) xoá. **Sửa xong: 3 → chạy lại (2) để áp dụng** |
| **7** Xem config | Kiểm tra bằng mắt trước khi chạy | In nguyên file JSON |
| **8** --check | Nghi máy thiếu quyền đọc gì đó | Liệt kê UDP / RAM / CPU / GPU / screencap đọc được không |
| **9** --diagnose | **Acc đỏ hoài không rejoin / nghi kick không phát hiện** | Chạy 1 lần: in UDP đang bao nhiêu gói/giây, Roblox có mở không, kết luận in_game/kicked/app_closed/unknown |
| **10** --stats | Đỡ phải mở web khi đang ở Termux | In RAM/CPU/GPU rồi thoát |

---

# 5. CẨM NANG TÌNH HUỐNG (LÀM GÌ KHI...)

## 5.1 Sáng mở web — checklist 30 giây

1. Chấm **trực tiếp** xanh? → web sống
2. Thẻ **Thiết bị**: máy ảo còn "đang chạy"? RAM/CPU có ngon không?
3. Acc chính còn 🟢? **Rejoin hôm nay** có tăng bất thường?
4. Nhật ký cuối trang: đêm qua có acc nào rớt mà không quay lại? (acc vẫn 🔴 bây giờ)
5. Acc 🔴 bây giờ → xử lý theo 5.2

## 5.2 Acc đang 🔴 — xử lý theo thứ tự

1. Đợi 1 phút — nếu auto rejoin bật, có thể nó đang trong cooldown/grace → xem cột Trạng thái đổi 🟡 chưa
2. Vẫn 🔴 → xem nhật ký: có dòng "Tự động rejoin" không?
   - Có nhưng acc vẫn đỏ → game mở lại nhưng rớt tiếp (server chết) → đợi server, hoặc bấm tay ⟳ Rejoin 1 lần nữa
   - Không có dòng nào → xem 5.5 (agent có vấn đề)
3. Muốn vào ngay không đợi: mở máy ảo qua app cloud phone → bấm game; hoặc ngồi máy thật thì dùng link trong modal rejoin
4. Server game chết (cả acc khác cũng đỏ hết): gì cũng không rejoin được cho tới khi server sống lại — tool sẽ tự tiếp tục thử (mỗi acc nghỉ 60s giữa 2 lần)

## 5.3 Đổi game cho 1 acc

Cách chuẩn — trên máy ảo (menu):
```
menu.py → 6 (Sửa config) → Enter qua các câu → trong menu tài khoản:
  s (sửa) → chọn acc → dán place_id mới → 0 (xong) → Lưu
→ menu 3 (dừng) → menu 2 (chạy lại)
```
Trên web cũng **Sửa** acc đó → đổi Place ID → Lưu (để web + agent khớp nhau).

## 5.4 Thêm acc treo (1 máy ảo mới)

1. Tạo máy ảo mới (Redfinger/VMOS) → cài Roblox + đăng nhập acc mới
2. Cài Termux + Python + tải agent.py, menu.py (như lần trước)
3. `menu.py` → 5 → Enter hết, **tên máy đặt khác** (`may-ao-02`), điền acc + place_id → 2 (chạy nền)
4. Web: **+ Thêm tài khoản** → điền tên + place_id + Thiết bị = `may-ao-02`
5. Acc mới hiện lên web → 🟢

## 5.5 Máy ảo hiện "mất kết nối" / acc đỏ hoài mà log không có gì

Agent không gọi được web. Thứ tự kiểm tra (trong máy ảo):
1. Mở Termux → `python3 menu.py` → nhìn dòng "Agent: ..." — nếu "khong chay" → menu 2 (chạy lại; có thể Termux bị kill lâu rồi)
2. Đang chạy mà web không thấy → menu 4 xem log: lỗi mạng? traceback?
3. Menu 8 (--check) + 9 (--diagnose) — gửi tôi màn hình chụp nếu không hiểu
4. Web Render có ngủ không? — web ngủ thì agent vẫn gọi được (gọi là tự dậy), nhưng lần đầu chậm ~1 phút

## 5.6 Nghi bị kick mà tool không rejoin (acc đỏ, app vẫn mở)

1. Máy ảo: `menu.py` → **9** (--diagnose)
2. Đọc dòng UDP:
   - UDP thấp (0–2 gói/s) mà kết luận `in_game` → giảm `udp_threshold` về 3 (menu 6)
   - UDP cao bất thường trên điện thoại thật → tăng lên 10–15 (nhiễu từ app khác)
   - Kết luận `unknown` → menu 8 xem vì sao không đọc được UDP
3. Sửa config xong: menu 3 → menu 2

## 5.7 Muốn acc chính KHÔNG bao giờ bị tự rejoin

Trên web → dòng acc đó → cột **Tự động** → bấm chuyển thành `Tắt`. Cái này ưu tiên hơn công tắc toàn cục. Rejoin tay thì vẫn bấm được bình thường.

## 5.8 Nghỉ treo vài giờ / bỏ đi lâu

- Máy ảo giữ nguyên (agent chạy nền vẫn canh) — không cần làm gì
- Muốn dừng hẳn: web → tắt công tắc **Tự động rejoin** + Lưu (acc rớt vẫn báo Discord, không tự mở lại), hoặc máy ảo `menu 3` dừng agent hẳn

## 5.9 Web bị hỏi lại mật khẩu admin/admin

Render free restart → database reset. Chỉ cần: đăng nhập admin/admin → đặt lại mật khẩu → nhập lại webhook Discord → Lưu. Danh sách acc + máy tự phục hồi nhờ agent báo lại. Muốn ít gặp: để agent chạy 24/24 (web không ngủ).

## 5.10 Discord không có tin nhắn

1. Web: công tắc **Thông báo Discord** bật? URL webhook còn nguyên?
2. **Gửi thử** — có tin: cấu hình ok, xem `Sự kiện` tích đúng chưa (acc rớt mà muốn báo thì phải có `Mất kết nối`)
3. Gửi thử không có tin: URL sai/chết → tạo lại webhook trong Discord, dán lại, Lưu

---

# 6. NHỮNG CON SỐ NÊN / KHÔNG NÊN CHỈNH

| Tham số | Mặc định | Nên chỉnh khi |
|---|---|---|
| `interval` | 10s | Máy yếu/ngoại mạng chậm → 15–20 (đỡ tốn pin, chậm phát hiện rớt tí) |
| `udp_threshold` | 5.0 | Điện thoại thật nhiều app → 10–15. Máy ảo cloud → giữ 5 |
| `grace_seconds` | 10 | UDP hay giật thành 0 vài giây (rejoin oan) → 20 |
| `screenshot_delay` | "6-8" | Game load chậm chụp đen → "10" |
| `auto_rejoin_cooldown` (web) | 60s | Server chết muốn tool thử dày hơn → 30. Muốn nhàn hơn → 120 |
| `notify_hot` (web) | 90% | Máy hay nóng → giảm 80 để báo sớm hơn |

Không đụng: `mode` (local cho máy ảo), `check_foreground`, `local_cooldown`, `fallback_local_rejoin` — đã chuẩn từ mẫu.

---

# 7. NHANH NHƯ SỐT — CÁC LỆNH GÕ TAY (không mở menu)

```bash
cd ~/rejoin-agent
python3 menu.py                          # mở menu (dùng cái này là đủ)
python3 agent.py --config config.json    # chạy agent trực tiếp
python3 agent.py --diagnose              # chẩn đoán rớt/kick
python3 agent.py --stats                 # RAM/CPU/GPU
python3 agent.py --check                 # kiểm tra quyền đọc máy
python3 agent.py --once                  # chạy đúng 1 nhịp rồi thoát (test nhanh)
tail -f ~/rejoin-agent/agent.log         # theo dõi log liên tục (Ctrl+C để thoát xem)
```
