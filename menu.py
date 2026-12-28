#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
REJOIN AGENT — MENU DIEU KHIEN TRONG TERMUX
Chay:   python3 menu.py
Menu cho phep: tao config (hoi tu buoc), sua config, chay/dung agent,
xem log, kiem tra may, chan doan, xem RAM/CPU/GPU.
Chi dung thu vien chuan Python — khong can pip install gi.
"""

from __future__ import annotations

import json
import os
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
    "accounts": [],
}


# ============================================================ nhap lieu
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
        print(f"  ✕ Phai la so tu {lo} den {hi}, nhap lai.")


def ask_float(prompt: str, default, lo, hi) -> float:
    while True:
        raw = ask(prompt, default)
        try:
            v = float(raw)
            if lo <= v <= hi:
                return v
        except ValueError:
            pass
        print(f"  ✕ Phai la so tu {lo} den {hi}, nhap lai.")


def ask_yes(prompt: str, default=True) -> bool:
    hint = "Y/n" if default else "y/N"
    raw = input(f"  {prompt} [{hint}]: ").strip().lower()
    if not raw:
        return default
    return raw in ("y", "yes", "1", "co")


def ask_url(prompt: str, default: str) -> str:
    while True:
        raw = ask(prompt, default)
        if not raw.startswith(("http://", "https://")):
            raw = "https://" + raw
        if raw.rstrip("/").count(".") >= 1 or raw.startswith("http://127.") or raw.startswith("http://192.168."):
            return raw.rstrip("/")
        print("  ✕ Link khong hop le (vd https://rejoin-manager.onrender.com), nhap lai.")


def ask_place(prompt: str) -> str:
    while True:
        raw = ask(prompt, "")
        digits = "".join(c for c in raw if c.isdigit())
        if digits:
            return digits
        print("  ✕ place_id la day so trong URL game (vd 1099835739059298961), nhap lai.")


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
            print("  ⚠ config.json loi doc — dung gia tri mac dinh.")
    return json.loads(json.dumps(TEMPLATE))


def cfg_save(cfg: dict) -> None:
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")


# ============================================================ tien trinh agent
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
        print("  ✕ Khong thay agent.py canh menu.py — hay de 2 file cung thu muc.")
        return False
    if not CONFIG_PATH.exists():
        print("  ⚠ Chua co config.json — chon 5 de tao truoc.")
        return False
    return True


# ============================================================ chuc nang
def run_foreground() -> None:
    if not need_files():
        return
    print()
    print("  Agent chay o cua so nay. NHAN Ctrl+C DE DUNG.")
    line()
    try:
        rc = subprocess.call(agent_cmd("--config", str(CONFIG_PATH)))
    except KeyboardInterrupt:
        print()
        rc = 0
    line()
    print(f"  Agent da dung. (ma ket thuc: {rc})")


def run_background() -> None:
    if not need_files():
        return
    running = find_agents()
    if running:
        print(f"  ⚠ Agent DANG chay nen roi (PID {running}). Chon 3 de dung truoc.")
        return
    try:
        log = open(LOG_PATH, "ab")
        p = subprocess.Popen(
            agent_cmd("--config", str(CONFIG_PATH)),
            stdout=log, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL, start_new_session=True,
        )
    except Exception as exc:
        print(f"  ✕ Khong khoi dong duoc: {exc}")
        return
    time.sleep(1.5)
    if p.poll() is not None:
        print("  ✕ Agent thoat ngay sau khi khoi dong — chon 4 xem log de biet loi.")
        return
    print(f"  ✓ Agent chay nen (PID {p.pid}). Log: agent.log (chon 4 de xem)")
    try:
        subprocess.run(["termux-wake-lock"], capture_output=True, timeout=5)
        print("  ✓ Da giu wake-lock (Termux khong bi ngu khi tat man hinh)")
    except Exception:
        pass
    print("  Tip: sau khi chay nen, co the tat cua so Termux nay di.")


def stop_background() -> None:
    pids = find_agents()
    if not pids:
        print("  Khong co agent nao dang chay.")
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
    print(f"  ✓ Da dung agent ({len(pids)} tien trinh).")


def tail_log() -> None:
    if not LOG_PATH.exists():
        print("  Chua co log nao (agent.log chua duoc tao).")
        return
    data = LOG_PATH.read_bytes()
    lines = data.decode("utf-8", "ignore").splitlines()
    print()
    line("─")
    for ln in lines[-30:]:
        print("  " + ln)
    line("─")
    print(f"  ({len(lines)} dong tong cong — hien 30 dong cuoi)")


def run_agent_flag(flag: str, title: str) -> None:
    if not AGENT.exists():
        print("  ✕ Khong thay agent.py.")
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


# ============================================================ tao config
def wizard_create() -> None:
    print()
    line("═")
    print("  TAO CONFIG MOI   (bam Enter = dung gia tri [mac dinh])")
    line("═")
    cfg = json.loads(json.dumps(TEMPLATE))

    cfg["dashboard"] = ask_url("Link web dashboard", cfg["dashboard"])
    cfg["device"] = ask("Ten may nay (hien tren web)", cfg["device"]) or cfg["device"]

    print("  Che do chay:")
    print("    1) Agent chay tren CHINH MAY nay (Termux / cloud phone)")
    print("    2) Agent chay tren may khac, dieu khien qua ADB")
    mode = ask("Chon 1 hoac 2", "1")
    if mode.strip() == "2":
        cfg["mode"] = "adb"
        cfg["adb_serial"] = ask("Serial ADB (vd 127.0.0.1:5555)", "127.0.0.1:5555")
    else:
        cfg["mode"] = "local"
        cfg.pop("adb_serial", None)

    cfg["interval"] = ask_int("Giay giua 2 lan bao ve web", cfg["interval"], 3, 300)
    cfg["screenshot_on_event"] = ask_yes("Chup man hinh gui Discord khi acc rot?", True)
    if cfg["screenshot_on_event"]:
        cfg["screenshot_delay"] = ask("Tre chup anh giay (so hoac khoang, vd 6-8)", cfg["screenshot_delay"])
    cfg["udp_threshold"] = ask_float("Nguong UDP goi/giay (dien thoai that nen 10-15)", cfg["udp_threshold"], 1.0, 100.0)
    cfg["grace_seconds"] = ask_int("Giay cho de xac nhan rot that (grace)", cfg["grace_seconds"], 0, 120)

    print()
    print("  THEM TAI KHOAN TREO   (Enter de bo qua)")
    accs = []
    while True:
        name = ask("Ten acc (ten hien thi tren web)", "")
        if not name:
            break
        pid = ask_place("place_id game (SO trong URL roblox.com/games/SO/...)")
        accs.append({"username": name, "place_id": pid, "job_id": ""})
        if not ask_yes("Them acc nua?", False):
            break
    cfg["accounts"] = accs

    print()
    line("═")
    print("  Tom tat:")
    print(f"    dashboard : {cfg['dashboard']}")
    print(f"    device    : {cfg['device']}  (mode: {cfg['mode']})")
    print(f"    bao moi   : {cfg['interval']}s | UDP >= {cfg['udp_threshold']} goi/s | grace {cfg['grace_seconds']}s")
    print(f"    chup anh  : {cfg['screenshot_on_event']} (delay {cfg.get('screenshot_delay')})")
    print(f"    so acc    : {len(accs)}")
    line("═")
    if ask_yes("Luu vao config.json?", True):
        cfg_save(cfg)
        print("  ✓ Da luu config.json")
        if not accs:
            print("  ⚠ Chua co acc nao — chon 6 de them sau (hoac them acc tren web).")
        print("  → Chon 1 de chay agent ngay.")
    else:
        print("  Khong luu.")


# ============================================================ sua config
def accounts_menu(cfg: dict) -> None:
    accs = cfg.setdefault("accounts", [])
    while True:
        print()
        print(f"  TAI KHOAN (dang co {len(accs)}):")
        if accs:
            for i, a in enumerate(accs, 1):
                print(f"    {i}. {a.get('username')}  place_id={a.get('place_id')}")
        else:
            print("    (trong)")
        print("  a) Them acc   s) Sua place_id   x) Xoa acc   0) Xong")
        c = input("  Chon: ").strip().lower()
        if c == "a":
            name = ask("Ten acc", "")
            if not name:
                continue
            pid = ask_place("place_id game")
            accs.append({"username": name, "place_id": pid, "job_id": ""})
            print("  ✓ Da them")
        elif c == "s":
            if not accs:
                print("  Chua co acc nao.")
                continue
            idx = ask_int("Sua acc so (1-" + str(len(accs)) + ")", 1, 1, len(accs))
            pid = ask_place("place_id moi")
            accs[idx - 1]["place_id"] = pid
            print("  ✓ Da sua")
        elif c == "x":
            if not accs:
                print("  Chua co acc nao.")
                continue
            idx = ask_int("Xoa acc so (1-" + str(len(accs)) + ")", 1, 1, len(accs))
            removed = accs.pop(idx - 1)
            print(f"  ✓ Da xoa {removed.get('username')}")
        elif c == "0":
            return


def wizard_edit() -> None:
    if not CONFIG_PATH.exists():
        print("  ⚠ Chua co config.json — chon 5 de tao truoc.")
        return
    cfg = cfg_load()
    print()
    line("═")
    print("  SUA CONFIG   (bam Enter = giu nguyen gia tri hien tai)")
    line("═")

    cfg["dashboard"] = ask_url("Link web dashboard", cfg.get("dashboard", TEMPLATE["dashboard"]))
    cfg["device"] = ask("Ten may (hien tren web)", cfg.get("device", "dien-thoai-01")) or cfg.get("device", "dien-thoai-01")

    cur_mode = str(cfg.get("mode", "local"))
    print(f"  Che do hien tai: {cur_mode} — 1) local  2) adb  Enter=giu nguyen")
    mode = ask("Chon", "")
    if mode.strip() == "2":
        cfg["mode"] = "adb"
        cfg["adb_serial"] = ask("Serial ADB", cfg.get("adb_serial", "127.0.0.1:5555"))
    elif mode.strip() == "1":
        cfg["mode"] = "local"
        cfg.pop("adb_serial", None)

    cfg["interval"] = ask_int("Giay giua 2 lan bao ve web", cfg.get("interval", 10), 3, 300)
    so = ask_yes("Chup man hinh khi rot?", bool(cfg.get("screenshot_on_event", True)))
    cfg["screenshot_on_event"] = so
    if so:
        cfg["screenshot_delay"] = ask("Tre chup anh (vd 6-8)", cfg.get("screenshot_delay", "6-8"))
    cfg["udp_threshold"] = ask_float("Nguong UDP goi/giay", cfg.get("udp_threshold", 5.0), 1.0, 100.0)
    cfg["grace_seconds"] = ask_int("Giay grace", cfg.get("grace_seconds", 10), 0, 120)

    accounts_menu(cfg)

    print()
    if ask_yes("Luu cac thay doi vao config.json?", True):
        cfg_save(cfg)
        print("  ✓ Da luu. Neu agent dang chay nen: chon 3 dung roi chay lai de ap dung.")
    else:
        print("  Khong luu.")


def show_config() -> None:
    if not CONFIG_PATH.exists():
        print("  ⚠ Chua co config.json (chon 5 de tao).")
        return
    try:
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"  ✕ config.json loi: {exc}")
        return
    print()
    line("═")
    print(f"  CONFIG HIEN TAI  ({CONFIG_PATH})")
    line("═")
    print(json.dumps(cfg, indent=2, ensure_ascii=False))
    line("═")
    print(f"  File day: {CONFIG_PATH}")


# ============================================================ menu chinh
MENU = """
  ╔══════════════════════════════════════════╗
  ║        REJOIN AGENT — MENU CHINH         ║
  ╠══════════════════════════════════════════╣
  ║  1) Chay agent ngay (cua so nay)         ║
  ║  2) Chay agent NEN (tat Termux van chay) ║
  ║  3) Dung agent nen                       ║
  ║  4) Xem log agent nen (30 dong cuoi)     ║
  ║  5) Tao config moi (hoi tu buoc)         ║
  ║  6) Sua config hien co                    ║
  ║  7) Xem config hien tai                   ║
  ║  8) Kiem tra may (--check)                ║
  ║  9) Chan doan phat hien rot (--diagnose)  ║
  ║ 10) Xem RAM / CPU / GPU (--stats)         ║
  ║  0) Thoat                                 ║
  ╚══════════════════════════════════════════╝"""


def main() -> None:
    while True:
        print(MENU)
        if CONFIG_PATH.exists():
            try:
                cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
                accs = cfg.get("accounts", [])
                print(f"  Config: {cfg.get('device','?')} → {cfg.get('dashboard','?')} ({len(accs)} acc)")
            except Exception:
                print("  Config: (doc loi)")
        else:
            print("  Config: CHUA CO — bam 5 de tao")
        running = find_agents()
        print(f"  Agent: {'DANG CHAY NEN (PID ' + ', '.join(map(str, running)) + ')' if running else 'khong chay'}")
        try:
            choice = input("  Chon so: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            print("  Tam biet!")
            return
        print()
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
            run_agent_flag("--check", "KIEM TRA QUYEN DOC MAY")
        elif choice == "9":
            run_agent_flag("--diagnose", "CHAN DOAN PHAT HIEN ROT / KICK")
        elif choice == "10":
            run_agent_flag("--stats", "RAM / CPU / GPU")
        elif choice == "0":
            print("  Tam biet!")
            return
        else:
            print("  ✕ Chon so trong menu (0-10).")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n  Tam biet!")
    except EOFError:
        print("\n  Tam biet!")
