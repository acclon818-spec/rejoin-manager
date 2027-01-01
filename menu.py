#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
REJOIN AGENT — MENU ĐIỀU KHIỂN TRONG TERMUX (tiếng Việt có dấu)
Chạy:   python3 menu.py
Chức năng: tạo config (hỏi từng bước), sửa config, chạy/dừng agent,
xem log, kiểm tra máy, chẩn đoán, xem RAM/CPU/GPU.
Chỉ dùng thư viện chuẩn Python — không cần pip install gì.
"""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

DIR = Path(__file__).resolve().parent
AGENT = DIR / "agent.py"
CONFIG_PATH = DIR / "config.json"
LOG_PATH = DIR / "agent.log"

TEMPLATE = {
    "dashboard": "https://rejoin-manager.onrender.com",
    "device": "dien-thoai-01",
    "mode": "local",
    "interval": 10,
    "grace_seconds": 10,
    "fallback_local_rejoin": True,
    "screenshot_on_event": True,
    "screenshot_delay": "6-8",
    "udp_threshold": 5.0,
    "udp_window": 1.5,
    "check_foreground": True,
    "local_cooldown": 60,
    "rejoin_game": True,
    "clean_before_rejoin": False,
    "accounts": [],
}


# ============================================================ nhập liệu
def ask(prompt: str, default="") -> str:
    suffix = f" [{default}]" if str(default) != "" else ""
    val = input(f"  {prompt}{suffix}: ").strip()
    return val if val else str(default)


def ask_int(prompt: str, default, lo, hi) -> int:
    while True:
        raw = ask(prompt, default)
        try:
            v = int(float(raw))
            if lo <= v <= hi:
                return v
        except ValueError:
            pass
        print(f"  ✕ Phải là số từ {lo} đến {hi}, nhập lại.")


def ask_float(prompt: str, default, lo, hi) -> float:
    while True:
        raw = ask(prompt, default)
        try:
            v = float(raw)
            if lo <= v <= hi:
                return v
        except ValueError:
            pass
        print(f"  ✕ Phải là số từ {lo} đến {hi}, nhập lại.")


def ask_yes(prompt: str, default=True) -> bool:
    hint = "Y/n" if default else "y/N"
    raw = input(f"  {prompt} [{hint}]: ").strip().lower()
    if not raw:
        return default
    return raw in ("y", "yes", "1", "co", "có")


def ask_url(prompt: str, default: str) -> str:
    while True:
        raw = ask(prompt, default)
        if not raw.startswith(("http://", "https://")):
            raw = "https://" + raw
        if raw.rstrip("/").count(".") >= 1 or raw.startswith("http://127.") or raw.startswith("http://192.168."):
            return raw.rstrip("/")
        print("  ✕ Link không hợp lệ (vd https://rejoin-manager.onrender.com), nhập lại.")


# ============================================================ link server / place_id
def parse_game_link(raw: str) -> dict:
    """
    Nhận vào 1 trong các dạng:
      - Số place_id thuần:            1099835739059298961
      - Link web / link share:        https://www.roblox.com/games/123/Ten-game?gameInstanceId=456
      - Link private server:          https://www.roblox.com/games/123/Ten-game?privateServerLinkId=456
      - Deeplink:                     roblox://placeId=123&gameInstanceId=456
    Trả về {"place_id":..., "job_id":..., "join_link":...} — trường trống = không có.
    """
    raw = (raw or "").strip()
    out = {"place_id": "", "job_id": "", "join_link": ""}
    if not raw:
        return out
    if raw.isdigit():
        out["place_id"] = raw
        return out

    m = re.search(r"/games/(\d+)", raw) or re.search(r"placeId=(\d+)", raw)
    if m:
        out["place_id"] = m.group(1)
    m = re.search(r"gameInstanceId=([\w\-]+)", raw)
    if m:
        out["job_id"] = m.group(1)
    m = re.search(r"privateServerLinkId=([\w\-]+)", raw)
    if m:
        # private server / link đặc biệt -> lưu nguyên link để agent mở trực tiếp
        out["join_link"] = raw
    return out


def ask_account_item(prompt: str) -> dict:
    """
    Hỏi 'place_id HOẶC dán link'. Trả về dict acc trường hợp hợp lệ, {} nếu bỏ qua.
    """
    raw = ask(prompt, "")
    if not raw:
        return {}
    p = parse_game_link(raw)
    if p["join_link"]:
        print(f"  ✓ Nhận link riêng (private server): place_id={p['place_id']}")
        return {"place_id": p["place_id"], "job_id": "", "join_link": p["join_link"]}
    if p["place_id"]:
        job = p["job_id"]
        extra = f" + server {job}" if job else ""
        print(f"  ✓ Nhận place_id={p['place_id']}{extra}")
        return {"place_id": p["place_id"], "job_id": job, "join_link": ""}
    print("  ✕ Không đọc được — hãy dán SỐ place_id hoặc LINK server, nhập lại.")
    return {}


def line(ch="─", n=48) -> None:
    print(ch * n)


# ============================================================ config
def cfg_load() -> dict:
    if CONFIG_PATH.exists():
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            print("  ⚠ config.json lỗi đọc — dùng giá trị mặc định.")
    return json.loads(json.dumps(TEMPLATE))


def cfg_save(cfg: dict) -> None:
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")


# ============================================================ tiến trình agent
def _proc_cmdlines() -> dict:
    out = {}
    for d in Path("/proc").iterdir():
        if d.name.isdigit():
            try:
                raw = (d / "cmdline").read_bytes().replace(b"\x00", b" ").decode("utf-8", "ignore").strip()
                if raw:
                    out[int(d.name)] = raw
            except Exception:
                pass
    return out


def find_agents() -> list:
    me = os.getpid()
    return [pid for pid, cmd in _proc_cmdlines().items()
            if "agent.py" in cmd and pid != me]


def agent_cmd(*args) -> list:
    return [sys.executable, str(AGENT), *args]


def need_files() -> bool:
    if not AGENT.exists():
        print("  ✕ Không thấy agent.py cạnh menu.py — hãy để 2 file cùng thư mục.")
        return False
    if not CONFIG_PATH.exists():
        print("  ⚠ Chưa có config.json — chọn 5 để tạo trước.")
        return False
    return True


# ============================================================ ADB nội bộ (không root)
def setup_adb_local() -> None:
    """
    Bật chế độ ADB trên CHÍNH máy này (cloud phone không root):
    Termux cài android-tools (có adb) → adb connect tới chính máy →
    agent chạy mode adb = chụp màn hình + dọn app nền hoạt động.
    """
    import subprocess as sp
    print()
    print("  ═══════ BẬT ADB NỘI BỘ — KHÔNG CẦN ROOT ═══════")
    print("  Cách này cho phép: chụp màn hình gửi Discord + dọn app nền,")
    print("  mà KHÔNG cần root — chỉ cần máy cho phép ADB.")
    print()
    print("  Cloud của ní phải MỞ 1 trong 2 thứ:")
    print("   • Nút/công tắc ADB trong settings của cloud (nhiều cloud có)")
    print("   • Hoặc: Cài đặt → Giới thiệu/About → bấm 7 lần 'Số bản build'")
    print("     → hiện 'Tùy chọn nhà phát triển' → bật 'Gỡ lỗi không dây'")
    print("     (Android 11+ sẽ hiện CỔNG + MÃ GHÉP ĐÔI — nhớ lấy)")

    print()
    if ask_yes("Cài công cụ adb cho Termux (android-tools, ~20MB)?", True):
        print("  ... đang cài (chờ 1-2 phút)")
        os.system("pkg install android-tools -y")

    def adb_devices():
        try:
            p = sp.run(["adb", "devices"], capture_output=True, timeout=15)
            return (p.stdout or b"").decode(errors="replace")
        except FileNotFoundError:
            print("  [!] chưa có lệnh adb — chạy lại và đồng ý cài android-tools")
            return ""
        except Exception as e:
            print(f"  [!] adb lỗi: {e}")
            return ""

    def adb_cmd(serial, *args, timeout=25):
        p = sp.run(["adb", "-s", serial] + list(args), capture_output=True, timeout=timeout)
        return (p.stdout or b""), (p.stderr or b"")

    serial = ""
    out = adb_devices()
    for ln in out.splitlines():
        ln = ln.strip()
        if ln.endswith("\tdevice"):
            cand = ln.split("\t")[0]
            print(f"  thấy thiết bị ADB sẵn: {cand}")
            if ask_yes(f"Dùng thiết bị này ({cand})?", True):
                serial = cand
                break

    if not serial and ask_yes("Có 'Gỡ lỗi không dây' đang bật (có cổng + mã ghép đôi)?", False):
        pair_addr = ask("Địa chỉ ghép đôi (vd 127.0.0.1:55555)", "").strip()
        pair_code = ask("Mã ghép đôi 6 số", "").strip()
        if pair_addr and pair_code:
            try:
                p = sp.run(["adb", "pair", pair_addr, pair_code],
                           capture_output=True, timeout=20)
                print("  " + (p.stdout or p.stderr or b"").decode(errors="replace").strip()[:120])
            except Exception as e:
                print(f"  [!] pair lỗi: {e}")
        cport = ask("Cổng KẾT NỐI trong 'Gỡ lỗi không dây' (vd 127.0.0.1:5555)", "").strip()
        if cport:
            try:
                p = sp.run(["adb", "connect", cport], capture_output=True, timeout=15)
                print("  " + (p.stdout or b"").decode(errors="replace").strip()[:120])
            except Exception as e:
                print(f"  [!] connect lỗi: {e}")

    if not serial:
        for port in ("127.0.0.1:5555", "127.0.0.1:21503"):
            try:
                p = sp.run(["adb", "connect", port], capture_output=True, timeout=10)
                txt = (p.stdout or b"").decode(errors="replace")
                if "connected" in txt.lower() or "already" in txt.lower():
                    serial = port
                    print(f"  kết nối được: {port}")
                    break
            except Exception:
                pass

    if not serial:
        out = adb_devices()
        for ln in out.splitlines():
            ln = ln.strip()
            if ln.endswith("\tdevice"):
                serial = ln.split("\t")[0]
                break
    if not serial:
        print()
        print("  [!] CHƯA kết nối được ADB. Kiểm tra lại:")
        print("   • Cloud có nút ADB/USB debugging trong settings chưa?")
        print("   • Gỡ lỗi không dây đã bật + cổng/mã lấy đúng chưa?")
        print("   • Một số cloud KHÔNG mở ADB cho gói trial — cần gói VIP")
        print("  → Không có ADB thì tool vẫn REJOIN ĐẦY ĐỦ, chỉ thiếu ảnh Discord + dọn nền.")
        return

    print(f"  kiểm tra quyền qua {serial}…")
    try:
        o, e = adb_cmd(serial, "shell", "id")
        if b"uid=" not in o:
            print("  [!] adb shell không phản hồi đúng:", e[:100])
            return
    except Exception as ex:
        print(f"  [!] không chạy được qua adb: {ex}")
        return
    try:
        o, e = adb_cmd(serial, "exec-out", "screencap", "-p", timeout=40)
        if o[:8] == b"\x89PNG\r\n\x1a\n":
            print(f"  ✅ CHỤP MÀN HÌNH QUA ADB THÀNH CÔNG ({len(o)//1024} KB) — ảnh Discord sẽ có!")
        else:
            print("  [!] chụp qua adb chưa được (máy chặn screencap? thử lại sau restart agent)")
    except Exception as ex:
        print(f"  [!] screencap qua adb lỗi: {ex}")

    # chon Chrome lam trinh duyet MAC DINH qua ADB — het man hoi "Mo bang?"
    # cho link web (phuong an du phong cua agent)
    try:
        p = sp.run(["adb", "-s", serial, "shell", "cmd", "role", "add-role-holder",
                    "android.app.role.BROWSER", "com.android.chrome"],
                   capture_output=True, timeout=15)
        txt = ((p.stdout or b"") + (p.stderr or b"")).decode(errors="replace").strip()
        print(f"  Chrome làm trình duyệt mặc định: {txt[:80] or 'OK'}")
    except Exception as e:
        print(f"  [!] đặt trình duyệt mặc định qua adb chưa được: {e}")
        print("      (không sao — agent đã mở thẳng Chrome bằng lệnh chỉ định app)")

    cfg = cfg_load()
    cfg["mode"] = "adb"
    cfg["serial"] = serial
    cfg_save(cfg)
    print()
    print(f"  ✅ ĐÃ LƯU CONFIG: mode=adb, serial={serial}")
    print("  → Bấm 3 (dừng) rồi 2 (chạy lại) để agent dùng ADB")
    print("  → Bấm 12 để test chụp màn hình, 11 để dọn app nền")


# ============================================================ chức năng
def run_foreground() -> None:
    if not need_files():
        return
    print()
    print("  Agent chạy ở cửa sổ này. NHẤN Ctrl+C ĐỂ DỪNG.")
    line()
    try:
        rc = subprocess.call(agent_cmd("--config", str(CONFIG_PATH)))
    except KeyboardInterrupt:
        print()
        rc = 0
    line()
    print(f"  Agent đã dừng. (mã kết thúc: {rc})")


def run_background() -> None:
    if not need_files():
        return
    running = find_agents()
    if running:
        print(f"  ⚠ Agent ĐANG chạy nền rồi (PID {running}). Chọn 3 để dừng trước.")
        return
    try:
        log = open(LOG_PATH, "ab")
        p = subprocess.Popen(
            agent_cmd("--config", str(CONFIG_PATH)),
            stdout=log, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL, start_new_session=True,
        )
    except Exception as exc:
        print(f"  ✕ Không khởi động được: {exc}")
        return
    time.sleep(1.5)
    if p.poll() is not None:
        print("  ✕ Agent thoát ngay sau khi khởi động — chọn 4 xem log để biết lỗi.")
        return
    print(f"  ✓ Agent chạy nền (PID {p.pid}). Log: agent.log (chọn 4 để xem)")
    try:
        subprocess.run(["termux-wake-lock"], capture_output=True, timeout=5)
        print("  ✓ Đã giữ wake-lock (Termux không bị ngủ khi tắt màn hình)")
    except Exception:
        pass
    print("  Tip: sau khi chạy nền, có thể tắt cửa sổ Termux này đi.")


def stop_background() -> None:
    pids = find_agents()
    if not pids:
        print("  Không có agent nào đang chạy.")
        return
    for pid in pids:
        try:
            os.kill(pid, signal.SIGTERM)
        except Exception:
            pass
    time.sleep(2.0)
    still = find_agents()
    for pid in still:
        try:
            os.kill(pid, signal.SIGKILL)
        except Exception:
            pass
    print(f"  ✓ Đã dừng agent ({len(pids)} tiến trình).")


def tail_log() -> None:
    if not LOG_PATH.exists():
        print("  Chưa có log nào (agent.log chưa được tạo).")
        return
    data = LOG_PATH.read_bytes()
    lines = data.decode("utf-8", "ignore").splitlines()
    print()
    line("─")
    for ln in lines[-30:]:
        print("  " + ln)
    line("─")
    print(f"  ({len(lines)} dòng tổng cộng — hiện 30 dòng cuối)")


def run_agent_flag(flag: str, title: str) -> None:
    if not AGENT.exists():
        print("  ✕ Không thấy agent.py.")
        return
    print()
    line("═")
    print(f"  {title}")
    line("═")
    try:
        subprocess.call(agent_cmd(flag))
    except KeyboardInterrupt:
        print()
    line()


# ============================================================ tạo config
def wizard_create() -> None:
    print()
    line("═")
    print("  TẠO CONFIG MỚI   (bấm Enter = dùng giá trị [mặc định])")
    line("═")
    cfg = json.loads(json.dumps(TEMPLATE))

    cfg["dashboard"] = ask_url("Link web dashboard", cfg["dashboard"])
    cfg["device"] = ask("Tên máy này (hiện trên web)", cfg["device"]) or cfg["device"]

    print("  Chế độ chạy:")
    print("    1) Agent chạy trên CHÍNH MÁY này (Termux / cloud phone)")
    print("    2) Agent chạy trên máy khác, điều khiển qua ADB")
    mode = ask("Chọn 1 hoặc 2", "1")
    if mode.strip() == "2":
        cfg["mode"] = "adb"
        cfg["adb_serial"] = ask("Serial ADB (vd 127.0.0.1:5555)", "127.0.0.1:5555")
    else:
        cfg["mode"] = "local"
        cfg.pop("adb_serial", None)

    cfg["interval"] = ask_int("Gửi báo cáo về web mỗi bao nhiêu giây? (nhỏ hơn = tin Discord tới nhanh hơn, nên 5-10)", cfg["interval"], 3, 300)
    cfg["screenshot_on_event"] = ask_yes("Chụp màn hình gửi Discord khi acc rớt?", True)
    if cfg["screenshot_on_event"]:
        cfg["screenshot_delay"] = ask("Trễ chụp ảnh giây (số hoặc khoảng, vd 6-8)", cfg["screenshot_delay"])
    cfg["udp_threshold"] = ask_float("Ngưỡng UDP gói/giây (điện thoại thật nên 10-15)", cfg["udp_threshold"], 1.0, 100.0)
    cfg["grace_seconds"] = ask_int("Giây chờ để xác nhận rớt thật (grace)", cfg["grace_seconds"], 0, 120)

    print()
    print("  KIỂU REJOIN khi acc rớt:")
    print("    1) Vào THẲNG GAME (roblox://placeId=...) — như cũ")
    print("    2) CHỈ MỞ APP Roblox (không vào thẳng game)")
    rj = ask("Chọn 1 hoặc 2", "1")
    cfg["rejoin_game"] = (rj.strip() != "2")
    if not cfg["rejoin_game"]:
        print("  → Khi acc rớt: chỉ mở app Roblox, acc tự bấm vào game (hoặc dùng link riêng nếu có)")

    print()
    print("  TĂNG TỐC: dọn app nền trước khi rejoin?")
    print("  (force-stop các app đang chạy nền để Roblox được RAM — cần ADB hoặc root)")
    cfg["clean_before_rejoin"] = ask_yes("Tự dọn app nền trước khi rejoin?", False)

    print()
    print("  THÊM TÀI KHOẢN TREO   (Enter để bỏ qua)")
    print("  Có thể dán SỐ place_id hoặc LINK server (private/share) đều được")
    accs = []
    while True:
        name = ask("Tên acc (hiển thị trên web)", "")
        if not name:
            break
        item = ask_account_item("place_id HOẶC link server")
        if not item:
            continue
        accs.append({"username": name, **item})
        if not ask_yes("Thêm acc nữa?", False):
            break
    cfg["accounts"] = accs

    print()
    line("═")
    print("  Tóm tắt:")
    print(f"    dashboard : {cfg['dashboard']}")
    print(f"    device    : {cfg['device']}  (mode: {cfg['mode']})")
    print(f"    báo mỗi   : {cfg['interval']}s | UDP ≥ {cfg['udp_threshold']} gói/s | grace {cfg['grace_seconds']}s")
    print(f"    chụp ảnh  : {cfg['screenshot_on_event']} (delay {cfg.get('screenshot_delay')})")
    print(f"    rejoin    : {'vào thẳng game' if cfg['rejoin_game'] else 'CHỈ MỞ APP Roblox'}")
    print(f"    dọn nền   : {'BẬT (trước khi rejoin)' if cfg.get('clean_before_rejoin') else 'tắt'}")
    print(f"    số acc    : {len(accs)}")
    line("═")
    if ask_yes("Lưu vào config.json?", True):
        cfg_save(cfg)
        print("  ✓ Đã lưu config.json")
        if not accs:
            print("  ⚠ Chưa có acc nào — chọn 6 để thêm sau (hoặc thêm acc trên web).")
        print("  → Chọn 1 để chạy agent ngay.")
    else:
        print("  Không lưu.")


# ============================================================ sửa config
def accounts_menu(cfg: dict) -> None:
    accs = cfg.setdefault("accounts", [])
    while True:
        print()
        print(f"  TÀI KHOẢN (đang có {len(accs)}):")
        if accs:
            for i, a in enumerate(accs, 1):
                tag = ""
                if a.get("join_link"):
                    tag = "  [link riêng]"
                elif a.get("job_id"):
                    tag = f"  [server {a['job_id']}]"
                print(f"    {i}. {a.get('username')}  place_id={a.get('place_id')}{tag}")
        else:
            print("    (trống)")
        print("  a) Thêm acc   s) Sửa acc   x) Xóa acc   0) Xong")
        c = input("  Chọn: ").strip().lower()
        if c == "a":
            name = ask("Tên acc", "")
            if not name:
                continue
            item = ask_account_item("place_id HOẶC link server")
            if not item:
                continue
            accs.append({"username": name, **item})
            print("  ✓ Đã thêm")
        elif c == "s":
            if not accs:
                print("  Chưa có acc nào.")
                continue
            idx = ask_int("Sửa acc số (1-" + str(len(accs)) + ")", 1, 1, len(accs))
            item = ask_account_item("place_id MỚI HOẶC link server")
            if not item:
                continue
            accs[idx - 1].update(item)
            print("  ✓ Đã sửa")
        elif c == "x":
            if not accs:
                print("  Chưa có acc nào.")
                continue
            idx = ask_int("Xóa acc số (1-" + str(len(accs)) + ")", 1, 1, len(accs))
            removed = accs.pop(idx - 1)
            print(f"  ✓ Đã xóa {removed.get('username')}")
        elif c == "0":
            return


def wizard_edit() -> None:
    if not CONFIG_PATH.exists():
        print("  ⚠ Chưa có config.json — chọn 5 để tạo trước.")
        return
    cfg = cfg_load()
    print()
    line("═")
    print("  SỬA CONFIG   (bấm Enter = giữ nguyên giá trị hiện tại)")
    line("═")

    cfg["dashboard"] = ask_url("Link web dashboard", cfg.get("dashboard", TEMPLATE["dashboard"]))
    cfg["device"] = ask("Tên máy (hiện trên web)", cfg.get("device", "dien-thoai-01")) or cfg.get("device", "dien-thoai-01")

    cur_mode = str(cfg.get("mode", "local"))
    print(f"  Chế độ hiện tại: {cur_mode} — 1) local  2) adb  Enter=giữ nguyên")
    mode = ask("Chọn", "")
    if mode.strip() == "2":
        cfg["mode"] = "adb"
        cfg["adb_serial"] = ask("Serial ADB", cfg.get("adb_serial", "127.0.0.1:5555"))
    elif mode.strip() == "1":
        cfg["mode"] = "local"
        cfg.pop("adb_serial", None)

    cfg["interval"] = ask_int("Gửi báo cáo về web mỗi bao nhiêu giây? (nhỏ hơn = tin Discord tới nhanh hơn, nên 5-10)", cfg.get("interval", 10), 3, 300)
    so = ask_yes("Chụp màn hình khi rớt?", bool(cfg.get("screenshot_on_event", True)))
    cfg["screenshot_on_event"] = so
    if so:
        cfg["screenshot_delay"] = ask("Trễ chụp ảnh (vd 6-8)", cfg.get("screenshot_delay", "6-8"))
    cfg["udp_threshold"] = ask_float("Ngưỡng UDP gói/giây", cfg.get("udp_threshold", 5.0), 1.0, 100.0)
    cfg["grace_seconds"] = ask_int("Giây grace", cfg.get("grace_seconds", 10), 0, 120)

    print(f"  Kiểu rejoin hiện tại: {'vào thẳng game' if cfg.get('rejoin_game', True) else 'CHỈ MỞ APP Roblox'}")
    print("    1) Vào thẳng game   2) Chỉ mở app Roblox   Enter=giữ nguyên")
    rj = ask("Chọn", "")
    if rj.strip() == "1":
        cfg["rejoin_game"] = True
    elif rj.strip() == "2":
        cfg["rejoin_game"] = False

    accounts_menu(cfg)

    print()
    if ask_yes("Lưu các thay đổi vào config.json?", True):
        cfg_save(cfg)
        print("  ✓ Đã lưu. Nếu agent đang chạy nền: chọn 3 dừng rồi chọn 2 chạy lại để áp dụng.")
    else:
        print("  Không lưu.")


def show_config() -> None:
    if not CONFIG_PATH.exists():
        print("  ⚠ Chưa có config.json (chọn 5 để tạo).")
        return
    try:
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"  ✕ config.json lỗi: {exc}")
        return
    print()
    line("═")
    print(f"  CONFIG HIỆN TẠI  ({CONFIG_PATH})")
    line("═")
    print(json.dumps(cfg, indent=2, ensure_ascii=False))
    line("═")
    print(f"  File này: {CONFIG_PATH}")


# ============================================================ menu chính
MENU_LINES = [
    "REJOIN AGENT — MENU CHÍNH",
    "",
    " 1) Chạy agent ngay (cửa sổ này)",
    " 2) Chạy agent NỀN (tắt Termux vẫn chạy)",
    " 3) Dừng agent nền",
    " 4) Xem log agent nền (30 dòng cuối)",
    " 5) Tạo config mới (hỏi từng bước)",
    " 6) Sửa config hiện có",
    " 7) Xem config hiện tại",
    " 8) Kiểm tra máy (--check)",
    " 9) Chẩn đoán phát hiện rớt (--diagnose)",
    " 10) Xem RAM / CPU / GPU (--stats)",
    " 11) Dọn app nền & tăng tốc (--clean)",
    " 12) Thử chụp màn hình (--shot)",
    " 13) Bật ADB nội bộ (KHÔNG cần root)",
    " 0) Thoát",
]
MENU_VER = "menu v2.3 (02/01)"

def _render_menu() -> str:
    """Khung ASCII đơn giản — vẽ được đúng trên MỌI terminal (kể cả cloud yếu),
    không dùng ký tự khung Unicode nặng dễ nát hình."""
    W = max(len(l) for l in MENU_LINES) + 2
    top = "  +" + "=" * W + "+"
    out = [top]
    for i, l in enumerate(MENU_LINES):
        if l == "":
            out.append("  +" + "-" * W + "+")
        elif i == 0:
            out.append("  |" + l.center(W) + "|")
        else:
            out.append("  | " + l.ljust(W - 2) + " |")
    out.append(top)
    return "\n".join(out)

MENU = _render_menu()


def _cls() -> None:
    """Xoá màn hình thật (ANSI) — hết hiện tượng frame cũ đè frame mới
    làm menu nhìn như đóng băng trên cloud phone."""
    try:
        sys.stdout.write("\033[2J\033[H")
        sys.stdout.flush()
    except Exception:
        pass


def main() -> None:
    while True:
        _cls()
        print(MENU)
        print(f"  {MENU_VER} — GÕ SỐ rồi NHẤN ENTER (phím ↵ màu xanh)")
        if CONFIG_PATH.exists():
            try:
                cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
                accs = cfg.get("accounts", [])
                rj = "vào game" if cfg.get("rejoin_game", True) else "chỉ mở app"
                print(f"  Config: {cfg.get('device','?')} → {cfg.get('dashboard','?')} ({len(accs)} acc, rejoin: {rj})")
            except Exception:
                print("  Config: (đọc lỗi)")
        else:
            print("  Config: CHƯA CÓ — bấm 5 để tạo")
        running = find_agents()
        print(f"  Agent: {'ĐANG CHẠY NỀN (PID ' + ', '.join(map(str, running)) + ')' if running else 'không chạy'}")
        try:
            choice = input("  Chọn số: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            print("  Tạm biệt!")
            return
        print()
        try:
            if choice == "1":
                run_foreground()
            elif choice == "2":
                run_background()
            elif choice == "3":
                stop_background()
            elif choice == "4":
                tail_log()
            elif choice == "5":
                wizard_create()
            elif choice == "6":
                wizard_edit()
            elif choice == "7":
                show_config()
            elif choice == "8":
                run_agent_flag("--check", "KIỂM TRA QUYỀN ĐỌC MÁY")
            elif choice == "9":
                run_agent_flag("--diagnose", "CHẨN ĐOÁN PHÁT HIỆN RỚT / KICK")
            elif choice == "10":
                run_agent_flag("--stats", "RAM / CPU / GPU")
            elif choice == "11":
                run_agent_flag("--clean", "DỌN APP NỀN & TĂNG TỐC")
                print("  Mẹo thêm cho máy mượt:")
                print("   • Roblox → Cài đặt → Đồ hoạ để mức THẤP (1-3)")
                print("   • Khởi động lại máy ảo 1 tuần 1-2 lần (hiệu quả nhất)")
                print("   • Không mở nhiều session Termux cùng lúc")
                print("   • Máy ảo nên chọn gói 4GB RAM trở lên")
            elif choice == "12":
                run_agent_flag("--shot", "THỬ CHỤP MÀN HÌNH")
                print("  Nếu thất bại: máy cần ROOT/ADB — bấm 13 để bật ADB nội bộ!")
            elif choice == "13":
                setup_adb_local()
            elif choice == "0":
                print("  Tạm biệt!")
                return
            else:
                print("  ✕ Chọn số trong menu (0-13).")
        except Exception as ex:
            print(f"  [!] LỖI khi chạy mục {choice}: {ex}")
            print("      (menu vẫn chạy — thử lại, hoặc bấm 9 để chẩn đoán)")
        # nhãn phản hồi rõ: bấm số xong LUÔN thấy dòng này
        try:
            input("  ─ Xong. Bấm Enter để về menu ─")
        except (EOFError, KeyboardInterrupt):
            print()
            return
        print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n  Tạm biệt!")
    except EOFError:
        print("\n  Tạm biệt!")
