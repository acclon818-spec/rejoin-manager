#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
REJOIN AGENT
=================================================================
Chay tren thiet bi (dien thoai / cloud phone / PC / Termux) de:
  1. Phat hien game con dang choi khong  <-- QUAN TRONG NHAT
  2. Do RAM / CPU / GPU cua thiet bi
  3. Gui "nhip tim" len dashboard
  4. Nhan lenh rejoin tu dashboard va tu dong vao lai game

QUY TAC BAT BUOC:
  Chi rejoin khi game THAT SU bi dut. KHONG BAO GIO rejoin theo hen gio.

CACH PHAT HIEN DISCONNECT (do that tren may that, khong doan):
  Khi bi kick / server tat / roi mang, Roblox VAN CHAY va VAN RENDER,
  nen pidof, CPU, logcat deu khong thay. CAI DUY NHAT DOI LA LUU LUONG:
      dang trong game : ~100-350 goi UDP den moi giay
      bi kick        : 0 goi
  Doc tu /proc/net/snmp + /proc/net/snmp6 -> KHONG CAN ROOT.

Hai kieu chay:
  local  -> agent chay TREN chinh may Android (Termux) hoac may tính
  adb    -> agent chay o may khac, dieu khien thiet bi qua `adb`

Chay:
    python3 agent.py --config config.json
    python3 agent.py --config config.json --once
    python3 agent.py --config config.json --stats     # in RAM/CPU/GPU
    python3 agent.py --config config.json --diagnose  # kiem tra tung bo do
    python3 agent.py --config config.json --check     # kiem tra quyen doc file
"""

from __future__ import annotations

import argparse
import base64
import json
import random
import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from urllib import request as urlrequest
from urllib.error import HTTPError, URLError

ROBLOX_PKG = "com.roblox.client"
DEFAULT_DETECT_CMD = f"pidof {ROBLOX_PKG}"


# ============================================================ HTTP
def http_json(url: str, payload: dict | None = None, timeout: int = 15) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urlrequest.Request(url, data=data, method="POST" if data else "GET")
    req.add_header("Content-Type", "application/json")
    try:
        with urlrequest.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8") or "{}")
    except HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        raise RuntimeError(f"HTTP {e.code}: {body}") from e
    except URLError as e:
        raise RuntimeError(f"Khong ket noi duoc dashboard: {e.reason}") from e


# ============================================================ SHELL / ADB
def adb(serial: str, *args: str, timeout: int = 20) -> str:
    cmd = ["adb"]
    if serial:
        cmd += ["-s", serial]
    cmd += list(args)
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (out.stdout or "") + (out.stderr or "")
    except FileNotFoundError:
        return ""
    except subprocess.TimeoutExpired:
        return ""


def open_deeplink(serial: str, link: str) -> None:
    if not link:
        return
    adb(serial, "shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", link)


# ==================================================== DON APP NEN (tang toc)
# app KHONG BAO GIO bi force-stop (chua chuoi nay trong ten package)
_KEEP_SUBS = (
    "roblox", "termux", "launcher", "inputmethod", "keyboard",
    "webview", "vending", "gms", "redfinger", "vmos", "geniuscloud",
    "cloudphone", "com.android.settings", "com.android.systemui",
)


def shell_run(cmd: str, timeout: int = 15) -> str:
    try:
        out = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return (out.stdout or "") + (out.stderr or "")
    except Exception:
        return ""


# ==================================================== GIAM SAT RAM / CPU / GPU
GPU_CANDIDATES = [
    ("/sys/class/kgsl/kgsl-3d0/gpu_busy_percentage", "pct", "Adreno"),
    ("/sys/class/kgsl/kgsl-3d0/gpubusy", "ratio", "Adreno"),
    ("/sys/class/mali0/utilization", "pct", "Mali"),
    ("/sys/devices/platform/mali.0/utilization", "pct", "Mali"),
    ("/sys/kernel/gpu/gpu_busy", "pct", "Mali"),
    ("/sys/devices/platform/ff9a0000.gpu/utilization", "pct", "Mali"),
    ("/sys/devices/platform/e8100000.gpu/utilization", "pct", "IMG"),
    ("/sys/class/devfreq/ff9a0000.gpu/load", "pct", "Mali"),
]

GPU_TEMP_PATHS = [
    "/sys/class/kgsl/kgsl-3d0/temp",
    "/sys/class/thermal/thermal_zone0/temp",
    "/sys/class/thermal/thermal_zone1/temp",
    "/sys/class/thermal/thermal_zone2/temp",
    "/sys/class/thermal/thermal_zone3/temp",
    "/sys/class/thermal/thermal_zone4/temp",
    "/sys/class/thermal/thermal_zone5/temp",
]

CPU_FREQ_PATH = "/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq"
BATTERY_PATH = "/sys/class/power_supply/battery/capacity"


class ResourceMonitor:
    """Doc /proc va /sys cua Android. Ho tro ca local lan qua adb."""

    def __init__(self, backend: str, serial: str = ""):
        self.backend = backend
        self.serial = serial
        self._prev_cpu: tuple[float, float] | None = None
        self._prev_at: float = 0.0
        self._gpu_name = ""

    # ------------------------------------------------------------ doc file
    def read_many(self, paths: list[str]) -> dict[str, str]:
        """Doc nhieu file trong 1 lan goi shell cho nhanh."""
        if self.backend == "adb":
            script = "; ".join(f"echo '@@{p}@@'; cat {p} 2>/dev/null" for p in paths)
            try:
                out = adb(self.serial, "shell", script, timeout=25)
            except Exception:
                return {}
            result: dict[str, str] = {}
            current = None
            buf: list[str] = []
            for line in out.splitlines():
                s = line.strip()
                if s.startswith("@@") and s.endswith("@@") and len(s) > 4:
                    if current is not None:
                        result[current] = "\n".join(buf).strip()
                    current = s[2:-2]
                    buf = []
                elif current is not None:
                    buf.append(line)
            if current is not None:
                result[current] = "\n".join(buf).strip()
            return result

        result = {}
        for p in paths:
            try:
                result[p] = Path(p).read_text(encoding="utf-8", errors="replace").strip()
            except Exception:
                result[p] = ""
        return result

    # ------------------------------------------------------------ CPU
    def cpu_percent(self) -> float:
        stat = self.read_many(["/proc/stat"]).get("/proc/stat", "")
        if not stat:
            return 0.0
        for line in stat.splitlines():
            if line.startswith("cpu "):
                try:
                    nums = [int(x) for x in line.split()[1:]]
                except ValueError:
                    return 0.0
                idle = nums[3] + (nums[4] if len(nums) > 4 else 0)
                total = sum(nums)
                now = time.time()
                pct = 0.0
                if self._prev_cpu and now > self._prev_at:
                    pt, pi = self._prev_cpu
                    dt, di = total - pt, idle - pi
                    if dt > 0:
                        pct = 100.0 * (1.0 - di / dt)
                self._prev_cpu = (total, idle)
                self._prev_at = now
                return round(max(0.0, min(100.0, pct)), 1)
        return 0.0

    # ------------------------------------------------------------ RAM
    def ram(self) -> tuple[float, float, float]:
        txt = self.read_many(["/proc/meminfo"]).get("/proc/meminfo", "")
        vals: dict[str, int] = {}
        for line in txt.splitlines():
            key, _, value = line.partition(":")
            try:
                vals[key.strip()] = int(value.strip().split()[0])
            except (ValueError, IndexError):
                continue
        total_kb = vals.get("MemTotal", 0)
        avail_kb = vals.get("MemAvailable", vals.get("MemFree", 0))
        if total_kb <= 0:
            return 0.0, 0.0, 0.0
        used_mb = (total_kb - avail_kb) / 1024.0
        total_mb = total_kb / 1024.0
        return round(used_mb, 1), round(total_mb, 1), round(100.0 * used_mb / total_mb, 1)

    # ------------------------------------------------------------ GPU
    def gpu(self) -> tuple[float, str]:
        data = self.read_many([p for p, _, _ in GPU_CANDIDATES])
        for path, kind, name in GPU_CANDIDATES:
            raw = data.get(path, "").strip()
            if not raw:
                continue
            try:
                if kind == "ratio":
                    a, _, b = raw.partition("/")
                    a, b = float(a), float(b)
                    if b <= 0:
                        continue
                    val = 100.0 * a / b
                else:
                    val = float(raw)
            except ValueError:
                continue
            if 0 <= val <= 100:
                self._gpu_name = name
                return round(val, 1), name
        return 0.0, self._gpu_name

    # ------------------------------------------------------------ nhiet do
    def temps(self) -> tuple[float, float]:
        data = self.read_many(GPU_TEMP_PATHS)
        cpu_t = gpu_t = 0.0
        for i, path in enumerate(GPU_TEMP_PATHS):
            raw = data.get(path, "").strip()
            if not raw:
                continue
            try:
                v = float(raw)
            except ValueError:
                continue
            if v > 1000:
                v /= 1000.0
            if not (10 <= v <= 120):
                continue
            if i == 0:
                gpu_t = v
            else:
                cpu_t = max(cpu_t, v)
        return round(cpu_t, 1), round(gpu_t, 1)

    def cpu_freq(self) -> int:
        raw = self.read_many([CPU_FREQ_PATH]).get(CPU_FREQ_PATH, "0").strip()
        try:
            return int(float(raw or 0) / 1000)
        except ValueError:
            return 0

    def battery(self) -> float:
        raw = self.read_many([BATTERY_PATH]).get(BATTERY_PATH, "0").strip()
        try:
            return round(float(raw or 0), 1)
        except ValueError:
            return 0.0

    def cpu_cores(self) -> int:
        txt = self.read_many(["/proc/cpuinfo"]).get("/proc/cpuinfo", "")
        n = txt.count("\nprocessor") + (1 if txt.startswith("processor") else 0)
        return max(1, n)

    def snapshot(self) -> dict:
        used, total, ram_pct = self.ram()
        gpu, gpu_name = self.gpu()
        cpu_t, gpu_t = self.temps()
        return {
            "cpu": self.cpu_percent(),
            "cpu_cores": self.cpu_cores(),
            "cpu_temp": cpu_t,
            "cpu_freq": self.cpu_freq(),
            "ram_used_mb": used,
            "ram_total_mb": total,
            "ram_pct": ram_pct,
            "gpu": gpu,
            "gpu_temp": gpu_t,
            "gpu_name": gpu_name,
            "battery": self.battery(),
        }


# ================================================ PHAT HIEN DISCONNECT BANG UDP
class DisconnectDetector:
    """
    Phat hien bi kick / server tat / roi mang bang cach do luu luong UDP.

    Vi sao dung UDP:
      - Khi bi kick, Roblox VAN CHAY, VAN RENDER -> pidof/CPU/logcat deu vo dung
      - So goi UDP den tu game server tut ve 0 -> day la dau hieu duy nhat chac chan
      - Doc /proc/net/snmp + snmp6 -> KHONG CAN ROOT

    Nguong mac dinh 5 goi/giay. Do thuc te: trong game 100-350 goi/giay,
    bi kick 0 goi/giay -> khoang cach rat rong, kho bao nham.
    """

    def __init__(self, backend: str, serial: str = "",
                 threshold: float = 5.0, window: float = 1.5):
        self.monitor = ResourceMonitor(backend, serial)
        self.threshold = threshold
        self.window = window

    # ------------------------------------------------------------ bo dem UDP
    def udp_in_datagrams(self) -> int | None:
        """Tong so goi UDP da den (IPv4 + IPv6) tu luc may khoi dong."""
        data = self.monitor.read_many(["/proc/net/snmp", "/proc/net/snmp6"])
        total = 0
        found = False
        for path in ("/proc/net/snmp", "/proc/net/snmp6"):
            txt = data.get(path, "")
            if not txt:
                continue
            lines = [l.split() for l in txt.splitlines() if l.strip()]
            for i, parts in enumerate(lines):
                if parts[0] in ("Udp:", "Udp6:") and i + 1 < len(lines):
                    nxt = lines[i + 1]
                    if nxt[0] != parts[0]:
                        continue
                    # cot dau tien cua Udp la InDatagrams
                    try:
                        total += int(nxt[1])
                        found = True
                    except (ValueError, IndexError):
                        continue
        return total if found else None

    def udp_rate(self) -> float | None:
        """So goi UDP den moi giay, do trong khoang `window` giay."""
        a = self.udp_in_datagrams()
        if a is None:
            return None
        time.sleep(self.window)
        b = self.udp_in_datagrams()
        if b is None:
            return None
        if b < a:                      # bo dem bi reset (may vua khoi dong)
            return None
        return (b - a) / self.window

    # ------------------------------------------------------------ tien trinh
    def process_pid(self, detect_cmd: str, shell) -> str:
        return (shell(detect_cmd) or "").strip()

    # ------------------------------------------------------------ foreground
    def foreground_is_roblox(self, shell) -> bool | None:
        """True neu Roblox la app dang mo. None neu khong kiem tra duoc."""
        out = shell("dumpsys window 2>/dev/null | grep -E 'mCurrentFocus|mFocusedApp'")
        if not out.strip():
            return None
        low = out.lower()
        if ROBLOX_PKG in low:
            return True
        if "mcurrentfocus" in low or "mfocusedapp" in low:
            return False
        return None


# ============================================================ AGENT
def _pidof_usable(agent) -> bool:
    """
    Kiem tra lenh pidof co THUC SU thay tien trinh cua app khac duoc khong.

    Termux / Android 7+: tien trinh bi cach ly -> pidof chi thay tien trinh
    cua chinh minh -> LUON tra ve rong -> khong dung duoc de phat hien disconnect.
    ADB shell: thay duoc tat ca -> dung duoc.

    Cach kiem tra: goi pidof voi mot app chac chan dang chay (system_server).
    Neu thay -> dung duoc. Neu khong thay -> khong dung duoc.
    """
    cache = getattr(agent, "_pidof_cache", None)
    if cache is not None:
        return cache

    ok = False
    for probe in ("pidof system_server", "pidof zygote", "pidof zygote64"):
        out = agent.shell(probe, timeout=8).strip()
        if out:
            ok = True
            break
    # Neu may khong phai Android (PC/Linux) thi probe se rong -> thu cach khac
    if not ok:
        out = agent.shell("pidof init 2>/dev/null; pidof systemd 2>/dev/null; "
                          "pgrep -x init 2>/dev/null", timeout=8).strip()
        ok = bool(out)

    agent._pidof_cache = ok
    return ok


def _num(val, default):
    """
    Doc so tu cau hinh. Khac voi "val or default": gia tri 0 duoc giu nguyen
    (vi du grace_seconds=0 nghia la rejoin ngay, khong phai dung mac dinh 10).
    """
    if val is None:
        return default
    try:
        return type(default)(val)
    except (TypeError, ValueError):
        return default


def _parse_delay(val) -> tuple[float, float]:
    """
    Doc khoang thoi gian cho truoc khi chup anh.
      "6-8"  -> (6.0, 8.0)      chon ngau nhien moi lan
      5      -> (5.0, 5.0)      co dinh
      [6, 8] -> (6.0, 8.0)
      "" / None -> (6.0, 8.0)
    """
    if val is None or val == "":
        return 6.0, 8.0
    if isinstance(val, (int, float)):
        return float(val), float(val)
    if isinstance(val, (list, tuple)) and len(val) >= 2:
        try:
            a, b = float(val[0]), float(val[1])
            return (min(a, b), max(a, b))
        except (TypeError, ValueError):
            return 6.0, 8.0
    if isinstance(val, str):
        parts = val.replace(" ", "").split("-")
        if len(parts) == 2:
            try:
                a, b = float(parts[0]), float(parts[1])
                return (min(a, b), max(a, b))
            except ValueError:
                pass
        try:
            v = float(val)
            return v, v
        except ValueError:
            pass
    return 6.0, 8.0


class Agent:
    def __init__(self, cfg: dict):
        self.base = cfg["dashboard"].rstrip("/")
        self.device = cfg.get("device") or "device-01"
        self.interval = _num(cfg.get("interval"), 10)
        self.mode = (cfg.get("mode") or "local").lower()      # "local" | "adb"
        self.serial = cfg.get("adb_serial") or ""
        self.detect_cmd = (cfg.get("detect_cmd") or DEFAULT_DETECT_CMD).strip()
        self.grace = _num(cfg.get("grace_seconds"), 10)
        self.fallback = bool(cfg.get("fallback_local_rejoin", True))
        self.shot_on_event = bool(cfg.get("screenshot_on_event", True))
        # Thoi gian cho truoc khi chup + gui anh (mac dinh 6-8s).
        # Nhan so don 5, hoac khoang "6-8", hoac [6, 8].
        self.shot_delay = _parse_delay(cfg.get("screenshot_delay", "6-8"))
        self.check_foreground = bool(cfg.get("check_foreground", True))
        self.udp_threshold = _num(cfg.get("udp_threshold"), 5.0)
        self.udp_window = _num(cfg.get("udp_window"), 1.5)
        self.accounts = cfg.get("accounts") or []
        # rejoin_game=True -> mo thang game (roblox://placeId=...)
        # rejoin_game=False -> CHI MO APP Roblox (khong vao thang game)
        self.rejoin_game = bool(cfg.get("rejoin_game", True))
        # don app nen truoc khi rejoin de Roblox duoc RAM (can ADB hoac root)
        self.clean_before_rejoin = bool(cfg.get("clean_before_rejoin", False))
        self.clean_keep = set(cfg.get("clean_keep") or [])
        self._last_clean = 0.0

        self.backend = "adb" if self.mode == "adb" else "local"
        self.monitor = ResourceMonitor(self.backend, self.serial)
        self.detector = DisconnectDetector(self.backend, self.serial,
                                           self.udp_threshold, self.udp_window)

        self.missing_since: float | None = None
        self._shot_taken = False
        self._shot_due: float | None = None
        self.shot_note = ""
        self._shot_last_ok: bool | None = None
        self.last_local_rejoin = 0.0
        self.cooldown = _num(cfg.get("local_cooldown"), 60)
        # theo doi viec vao game de TU DONG THU lai kieu link khac neu chua vao duoc
        self._join_state: dict = {}

    # ---------------------------------------------------------- shell
    def shell(self, cmd: str, timeout: int = 15) -> str:
        if self.backend == "adb":
            return adb(self.serial, "shell", cmd, timeout=timeout)
        return shell_run(cmd, timeout=timeout)

    # ---------------------------------------------------------- phat hien
    def detect_state(self) -> tuple[str, dict]:
        """
        Tra ve (trang thai, thong tin chan doan).

        in_game     : dang choi that su (co luu luong UDP)
        kicked      : app con chay nhung 0 luu luong -> bi kick / server tat
        app_closed  : khong thay tien trinh roblox
        background  : roblox khong phai app dang mo (nguoi dung chuyen app)
        unknown     : khong the xac dinh -> KHONG rejoin (co tinh khong doan)
        """
        info: dict = {}

        pid = self.detector.process_pid(self.detect_cmd, self.shell)
        info["pid"] = pid

        # Termux / Android 7+: khong the thay tien trinh cua app khac
        # (PID namespace cach ly). Truong hop nay phai dua vao LUU LUONG UDP,
        # khong phai vao pidof. Chi bao app_closed khi pidof THAT SU chay duoc
        # va xac nhan khong co app nao.
        pid_check_usable = _pidof_usable(self)
        if not pid:
            if not pid_check_usable:
                # Khong kiem tra duoc tien trinh -> do UDP de phan biet
                rate = self.detector.udp_rate()
                info["udp_goi_moi_giay"] = round(rate, 1) if rate is not None else None
                if rate is None:
                    return "unknown", {"ly_do": "khong doc duoc bo dem UDP"}
                if rate >= self.udp_threshold:
                    return "in_game", {"ly_do": f"UDP {rate:.0f} goi/s (pidof khong dung duoc)"}
                return "kicked", {"ly_do": f"chi {rate:.1f} goi/s, khong thay tien trinh"}
            return "app_closed", {"ly_do": "khong thay tien trinh roblox"}

        if self.check_foreground:
            fg = self.detector.foreground_is_roblox(self.shell)
            info["foreground"] = fg
            if fg is False:
                return "background", {"ly_do": "roblox khong phai app dang mo"}

        rate = self.detector.udp_rate()
        info["udp_goi_moi_giay"] = round(rate, 1) if rate is not None else None
        if rate is None:
            return "unknown", {"ly_do": "khong doc duoc bo dem UDP"}
        if rate >= self.udp_threshold:
            return "in_game", {"ly_do": f"UDP {rate:.0f} goi/s"}
        return "kicked", {"ly_do": f"chi {rate:.1f} goi/s (< {self.udp_threshold})"}

    # ---------------------------------------------------------- bao cao
    def build_items(self, detected: str, state: str) -> list[dict]:
        items = []
        for acc in self.accounts:
            username = (acc.get("username") or "").strip()
            if not username:
                continue
            items.append({
                "username": username,
                "place_id": (acc.get("place_id") or "").strip(),
                "job_id": (acc.get("job_id") or "").strip(),
                "detected": detected,
                "state": state,
            })
        return items

    # ---------------------------------------------------------- thuc thi
    # ---------------------------------------------------------- mo game / rejoin
    def _join_links(self, acc: dict) -> list:
        """
        Danh sach link de vao game, sap theo do tin cay:
        0) roblox://navigation/play_from_website — dinh dang CHINH ROBLOX WEBSITE dung
           khi bam Play tren dien thoai -> tin cay nhat de tu vao game
        1) roblox://placeId=... — dinh dang cu
        2) roblox://navigation/play?placeId=... — phuong an thu 3 cho app moi
        3) https://www.roblox.com/games/...?launchmode=play — App Links hoac trinh duyet
        Neu acc co join_link rieng (private server) -> dung nguyen link do.
        """
        jl = (acc.get("join_link") or "").strip()
        if jl and jl.startswith(("roblox://", "https://www.roblox.com",
                                 "https://roblox.com", "http://www.roblox.com")):
            return [jl]
        if jl:
            # link rac (dai dang so / khong phai link roblox) -> BO QUA,
            # dung place_id nhu binh thuong
            print(f"[!] {acc.get('username')}: join_link khong hop le -> bo qua, dung Place ID")
        place = (acc.get("place_id") or "").strip()
        if not place:
            return []
        job = (acc.get("job_id") or "").strip()
        job_q = f"&gameInstanceId={job}" if job else ""
        return [
            f"roblox://navigation/play_from_website?placeId={place}{job_q}",
            f"roblox://placeId={place}{job_q}",
            f"roblox://navigation/play?placeId={place}{job_q}",
            f"https://www.roblox.com/games/{place}?launchmode=play{job_q}",
        ]

    def _am_open(self, link: str) -> tuple[int, str]:
        """Mo link chi dinh app CU THE — khong bao gio de Android hoi 'Mo bang?'.
        Thu tu: Roblox (bai toan) -> [link web] Chrome (bai toan) -> he thong.
        Roblox tu choi moi den Chrome; ca 2 kho moi de he thong quyet."""
        web = link.startswith("http://") or link.startswith("https://")
        pkgs = ["com.roblox.client"]
        if web:
            pkgs.append("com.android.chrome")  # link web mo thang Chrome, khong chooser

        last = (1, "")
        for pkg in pkgs:
            if self.mode == "adb":
                out = adb(self.serial, "shell", "am", "start", "-a",
                          "android.intent.action.VIEW", "-d", link, pkg)
                bad = ("Error" in out) or ("error" in out) or ("Exception" in out)
                rc = 1 if bad else 0
            else:
                rc, out = _run("am", "start", "-a", "android.intent.action.VIEW",
                               "-d", link, pkg)
                bad = ("Error" in out) or ("Exception" in out) or rc != 0
                rc = 1 if bad else 0
            if rc == 0:
                return 0, out
            last = (rc, out)

        # lan cuoi cung: he thong tu quyet (chi khi ca Roblox lẫn Chrome khong co)
        if self.mode == "adb":
            out = adb(self.serial, "shell", "am", "start", "-a",
                      "android.intent.action.VIEW", "-d", link)
            bad = ("Error" in out) or ("error" in out) or ("Exception" in out)
            return (1 if bad else 0), out
        rc, out = _run("am", "start", "-a", "android.intent.action.VIEW", "-d", link)
        return rc, out

    def execute(self, actions: list[dict]) -> None:
        # don app nen truoc khi mo game (neu bat) — chi lam 1 lan / 2 phut,
        # CHAY KHI CO LENH REJOIN (khong chay voi lenh chup anh)
        if any(a.get("username") for a in actions) and self.clean_before_rejoin \
                and time.time() - self._last_clean > 120:
            self.clean_background()
            time.sleep(1.0)  # cho he thong giai phong RAM xong
        for act in actions:
            if act.get("shot"):
                # server xin anh man hinh ngay (thong bao qua tai / mat anh)
                self._shot_request()
                continue
            who = act.get("username")
            acc = next((a for a in self.accounts
                        if (a.get("username") or "").strip() == who), None) or {}
            # uu tien: link tu WEB > link trong config > place_id tu web/config
            # place_id tu WEB chi nhan khi hop le (so <=13 chu so) — rac bi bo qua
            web_pid = (act.get("place_id") or "").strip()
            cfg_pid = (acc.get("place_id") or "").strip()
            pid = web_pid if (web_pid.isdigit() and len(web_pid) <= 13) else cfg_pid
            eff = {
                "username": who,
                "place_id": pid,
                "job_id": (act.get("job_id") or acc.get("job_id") or "").strip(),
                "join_link": (act.get("join_link") or acc.get("join_link") or "").strip(),
            }
            join_link = eff["join_link"]
            if not self.rejoin_game and not join_link:
                # che do CHI MO APP Roblox
                self.open_app_only()
                print(f"[REJOIN] {who} -> chỉ mở app Roblox")
                continue
            links = self._join_links(eff)
            if not links:
                print(f"[!] {who}: thiếu Place ID, bỏ qua")
                continue
            # rejoin moi -> bat dau tu dinh dang tin cay nhat
            self._join_state[who] = {"links": links, "idx": 0, "ts": time.time()}
            self._open_for(who, links[0])

    def _open_for(self, who: str, link: str) -> None:
        try:
            rc, out = self._am_open(link)
            if rc != 0:
                print(f"[!] {who}: am start báo lỗi ({rc}): {out[:140]}")
            else:
                print(f"[REJOIN] {who} -> {link[:100]}")
        except Exception as e:
            print(f"[ERR] {who}: {e}")

    def _retry_joins(self, now: float, detected: str, state: str) -> None:
        """
        Neu vua rejoin ma sau ~40s acc VAN CHUA vao game -> thu dinh dang link ke tiep.
        CHI coi la THANH CONG khi state == 'in_game' (UDP thuc su chay).
        background (Roblox mo nhung khong trong game), kicked, app_closed, offline
        deu la CHUA vao game -> tiep tuc doi thu link ke tiep.
        """
        if not self._join_state:
            return
        if state == "in_game":
            # vao game that su (UDP chay) -> xong
            self._join_state.clear()
            return
        if state == "unknown":
            return  # khong biet trang thai -> cho them, khong doan bua
        for who, st in list(self._join_state.items()):
            if now - st["ts"] < 40:
                continue
            if st["idx"] >= len(st["links"]) - 1:
                print(f"[!] {who}: đã thử hết {len(st['links'])} kiểu link mà chưa vào game "
                      f"— kiểm tra: 1) menu 6 kiểu rejoin phải là 'Vào thẳng game'; "
                      f"2) Place ID đúng chưa (Blox Fruits = 2753915549)")
                self._join_state.pop(who, None)
                continue
            st["idx"] += 1
            st["ts"] = now
            link = st["links"][st["idx"]]
            print(f"[REJOIN] {who} chưa vào game -> thử kiểu link thứ {st['idx'] + 1}/{len(st['links'])}")
            self._open_for(who, link)

    # ---------------------------------------------------------- don app nen
    def _root_ok(self) -> bool:
        """Kiem tra xem co quyen root (Termux tro len) khong."""
        if getattr(self, "_root_cache", None) is not None:
            return self._root_cache
        root = False
        if self.mode == "adb":
            root = True  # adb shell la nguoi dung shell, force-stop duoc
        else:
            rc, out = _run("id", "-u")
            if out.strip() == "0":
                root = True
            else:
                rc2, out2 = _run("su", "-c", "id -u")
                root = out2.splitlines()[-1].strip() == "0" if out2.strip() else False
        self._root_cache = root
        return root

    def _list_third_party(self) -> list | None:
        """Liet ke app ben thu 3 (khong tinh app he thong). None = khong lam duoc."""
        if self.mode == "adb":
            out = adb(self.serial, "shell", "pm", "list", "packages", "-3")
        else:
            if not self._root_ok():
                return None
            rc, idout = _run("id", "-u")
            if idout.strip() == "0":
                out = _run("pm", "list", "packages", "-3")[1]
            else:
                out = _run("su", "-c", "pm list packages -3")[1]
        pkgs = []
        for ln in out.splitlines():
            ln = ln.strip()
            if ln.startswith("package:"):
                pkgs.append(ln[len("package:"):])
        return pkgs

    def _force_stop(self, pkg: str) -> bool:
        if self.mode == "adb":
            out = adb(self.serial, "shell", "am", "force-stop", pkg)
            bad = ("Exception" in out) or ("Error" in out)
            return not bad
        if _run("id", "-u")[1].strip() == "0":
            rc, out = _run("am", "force-stop", pkg)
        else:
            rc, out = _run("su", "-c", f"am force-stop {pkg}")
        bad = ("Exception" in out) or ("Error" in out) or rc != 0
        return not bad

    def clean_background(self, quiet: bool = False) -> dict:
        """
        Force-stop cac app nen (ben thu 3) tru Roblox/Termux/app he thong
        de Roblox duoc RAM. Can ADB (che do adb) hoac root (che do local).
        """
        now = time.time()
        result = {"ok": False, "stopped": 0, "skipped": 0, "total": 0, "msg": ""}
        if now - self._last_clean < 120 and not quiet:
            result["msg"] = "moi don gan day, bo qua (cho 2 phut giua 2 lan)"
            return result

        pkgs = self._list_third_party()
        if pkgs is None:
            result["msg"] = ("may chua root va khong chay che do ADB -> khong don nen duoc. "
                             "Cach thay the: khoi dong lai may ao (hieu qua nhat), "
                             "hoac bat che do ADB trong config")
            if not quiet:
                print(f"[CLEAN] {result['msg']}")
            return result

        keep = set(self.clean_keep)
        for p in pkgs:
            if p in keep or any(k in p for k in _KEEP_SUBS):
                result["skipped"] += 1
                continue
            result["total"] += 1
            if self._force_stop(p):
                result["stopped"] += 1

        self._last_clean = now
        result["ok"] = True
        if not quiet:
            print(f"[CLEAN] da don {result['stopped']}/{result['total']} app nen "
                  f"(bo qua {result['skipped']} app he thong/can thiet)")
        return result

    def open_app_only(self) -> None:
        """CHI mo app Roblox (khong deeplink vao game)."""
        import os
        if self.mode == "adb":
            adb(self.serial, "shell", "monkey", "-p", "com.roblox.client",
                "-c", "android.intent.category.LAUNCHER", "1")
            return
        is_android = os.path.exists("/system/bin/am") or os.path.exists("/system/build.prop")
        if is_android:
            rc, out = _run("monkey", "-p", "com.roblox.client",
                           "-c", "android.intent.category.LAUNCHER", "1")
            if rc != 0:
                # du phong: am start theo launcher intent
                rc2, out2 = _run("am", "start", "-c", "android.intent.category.LAUNCHER",
                                 "-n", "com.roblox.client/com.roblox.client.ActivityNative")
                if rc2 != 0:
                    print(f"[!] khong mo duoc app Roblox ({rc}/{rc2}): {out[:120]} {out2[:120]}")
            return
        webbrowser.open("https://www.roblox.com/discover")

    def open_local(self, deeplink: str, url: str) -> None:
        """
        Mo game tren chinh may dang chay agent (du phong, giu lai cho tuong thich).
        Android/Termux: webbrowser.open() vo dung (khong co browser trong PATH).
        Phai goi `am start` cua Android de mo app Roblox bang deeplink.
        May tinh (PC/Mac/Linux): van dung webbrowser mo trinh duyet.
        """
        import os
        is_android = os.path.exists("/system/bin/am") or os.path.exists("/system/build.prop")

        if is_android:
            target = deeplink or url
            if not target:
                print("[!] thieu link de mo game")
                return
            rc, out = _run("am", "start", "-a", "android.intent.action.VIEW", "-d", target)
            if rc != 0:
                print(f"[!] am start loi ({rc}): {out[:200]}")
            return

        webbrowser.open(url or deeplink)

    def local_rejoin(self) -> None:
        """Rejoin ngay khi khong lien lac duoc dashboard."""
        now = time.time()
        if now - self.last_local_rejoin < self.cooldown:
            return
        self.last_local_rejoin = now
        actions = [
            {"username": a.get("username"), "deeplink": _deeplink(a), "url": _weburl(a)}
            for a in self.accounts
            if a.get("username")
        ]
        actions = [a for a in actions if a["deeplink"] or a["url"]]
        if actions:
            print("[LOCAL] dashboard khong phan hoi -> tu rejoin tai cho")
            self.execute(actions)

    # ---------------------------------------------------------- anh chup
    def _adb_ensure(self) -> None:
        """Che do adb voi serial mang (ip:port — cloud phone / adb khong day):
        tu `adb connect` truoc khi dung (idempotent, nhanh)."""
        if self.mode == "adb" and self.serial and ":" in self.serial:
            try:
                out = subprocess.run(["adb", "connect", self.serial],
                                     capture_output=True, timeout=10)
                txt = (out.stdout or out.stderr or b"").decode(errors="replace").strip()
                print(f"[adb] connect {self.serial}: {txt[:70]}")
            except Exception as e:
                print(f"[!] adb connect loi: {e}")

    def capture_screenshot(self) -> bytes | None:
        self.shot_note = ""
        try:
            if self.mode == "adb":
                self._adb_ensure()
                cmds = [["adb"]]
                if self.serial:
                    cmds[0] += ["-s", self.serial]
                cmds[0] += ["exec-out", "screencap", "-p"]
            else:
                # Termux khong co screencap trong PATH -> goi truc tiep /system/bin
                import shutil
                sc = shutil.which("screencap") or (
                    "/system/bin/screencap" if Path("/system/bin/screencap").exists() else None)
                if not sc:
                    self.shot_note = "khong tim thay lenh screencap"
                    print(f"[!] {self.shot_note}")
                    self._shot_last_ok = False
                    return None
                cmds = [[sc, "-p"]]
                # Android CHAN app thuong chup man hinh — neu may co root (su)
                # thi thu them lan thu 2 chay voi quyen root
                if self._root_ok():
                    cmds.append(["su", "-c", f"{sc} -p"])
            data = b""
            for i, cmd in enumerate(cmds):
                out = subprocess.run(cmd, capture_output=True, timeout=40)
                data = out.stdout or b""
                if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) <= 8 * 1024 * 1024:
                    self.shot_note = f"ok ({len(data)//1024} KB)"
                    self._shot_last_ok = True
                    return data
                if len(cmds) > 1 and i == 0:
                    print(f"[!] chup truc tiep bi chan -> thu lai voi quyen root (su)...")
            if not data:
                err = (out.stderr or b"").decode(errors="replace").strip().splitlines()
                self.shot_note = err[-1][:100] if err else "screencap tra ve rong"
                print(f"[!] KHONG chup duoc man hinh: {self.shot_note}")
                if len(cmds) == 1 and self.mode != "adb":
                    print("    -> Android CHAN chup man hinh khi may chua root va khong chay che do ADB.")
                    print("       Cach khac phuc: BAT ROOT trong settings may ao (Redfinger/VMOS: Root = ON),")
                    print("       hoac bat che do ADB trong config.")
                self._shot_last_ok = False
            else:
                self.shot_note = f"anh {len(data)//1024}KB (qua 8MB)"
                print(f"[!] {self.shot_note}")
                self._shot_last_ok = False
        except FileNotFoundError:
            self.shot_note = "khong co lenh screencap"
            print(f"[!] {self.shot_note}")
            self._shot_last_ok = False
        except Exception as e:
            self.shot_note = str(e)[:100]
            print(f"[!] chup man hinh loi: {e}")
            self._shot_last_ok = False
        return None

    def upload_screenshot(self, data: bytes) -> bool:
        try:
            http_json(f"{self.base}/api/agent/screenshot",
                      {"device": self.device, "image": base64.b64encode(data).decode()},
                      timeout=40)
            print(f"[{_clock()}] da gui anh chup man hinh ({len(data)//1024} KB)")
            return True
        except Exception as e:
            print(f"[!] gui anh chup that bai: {e}")
            return False

    # ---------------------------------------------------------- chup anh
    def wait_shot(self) -> None:
        """
        Cho den khi qua `screenshot_delay` roi chup + gui anh.
        Goi TRUOC khi bao offline, de Discord nhan duoc thong bao kem anh
        trong cung mot tin (khong phai tin truoc, anh sau).
        """
        if self._shot_taken or not self.shot_on_event or self._shot_due is None:
            return
        rest = self._shot_due - time.time()
        if rest > 0:
            time.sleep(rest)
        self._shot_taken = True
        png = self.capture_screenshot()
        if png:
            self.upload_screenshot(png)

    def _shot_request(self) -> None:
        """Server xin anh man hinh NGAY (khong cho delay) — de dinh kem
        vao thong bao Discord (vi du: thiet bi qua tai)."""
        # da co lich chup cho su kien khac -> de lich do tu chup (dung delay)
        if self._shot_due is not None and not self._shot_taken:
            print(f"[{_clock()}] da co lich chup man hinh — bo qua yeu cau moi")
            return
        png = self.capture_screenshot()
        if png:
            print(f"[{_clock()}] chup man hinh theo yeu cau web ({len(png)//1024} KB)")
            self.upload_screenshot(png)

    def _maybe_shot(self, now: float) -> None:
        """
        Chup + gui anh sau khi cho `screenshot_delay` giay.
        Mac dinh 6-8s (chon ngau nhien) de tranh may nao cung bam mot luc,
        va de man hinh co thoi gian hien ro trang thai that.
        """
        if self._shot_taken or not self.shot_on_event:
            return
        if self._shot_due is None:
            lo, hi = self.shot_delay
            delay = random.uniform(lo, hi) if hi > lo else float(lo)
            self._shot_due = now + delay
            if delay > 0:
                print(f"[{_clock()}] cho {delay:.1f}s roi chup man hinh")
        if now < self._shot_due:
            return
        self._shot_taken = True
        png = self.capture_screenshot()
        if png:
            self.upload_screenshot(png)

    # ---------------------------------------------------------- vong lap
    def tick(self) -> None:
        now = time.time()
        state, info = self.detect_state()

        if state in ("in_game", "background", "unknown"):
            # KHONG co disconnect -> bao online, KHONG BAO GIO rejoin
            if self.missing_since is not None:
                print(f"[{_clock()}] game da on dinh tro lai")
            self.missing_since = None
            self._shot_taken = False
            self._shot_due = None
            detected = "online"
        else:
            # kicked | app_closed -> day moi la disconnect that
            if self.missing_since is None:
                self.missing_since = now
                print(f"[{_clock()}] PHAT HIEN {state.upper()} ({info.get('ly_do')}) "
                      f"-> cho {self.grace}s xac nhan")
            down_for = now - self.missing_since
            if down_for >= self.grace:
                detected = "offline"
                self._maybe_shot(now)
                print(f"[{_clock()}] disconnect da keo dai {int(down_for)}s -> bao offline")
            else:
                # Van trong thoi gian xac nhan -> coi nhu online, KHONG rejoin
                detected = "online"

        # Neu dang cho chup anh thi cho xong truoc -> Discord nhan 1 tin co anh luon
        if detected == "offline":
            self.wait_shot()

        stats = self.monitor.snapshot()
        stats["mode"] = self.mode
        print(f"[{_clock()}] {state:<11} | CPU {stats['cpu']:.0f}% | "
              f"RAM {stats['ram_used_mb']:.0f}/{stats['ram_total_mb']:.0f}MB "
              f"({stats['ram_pct']:.0f}%) | GPU {stats['gpu']:.0f}% {stats['gpu_name']}".rstrip())

        items = self.build_items(detected, state)
        if not items:
            print("[!] Chua cau hinh tai khoan nao")
            return

        try:
            res = http_json(
                f"{self.base}/api/agent/heartbeat",
                {"device": self.device, "items": items, "device_stats": stats,
                 "shot_ok": self._shot_last_ok, "shot_note": (self.shot_note or "")[:100]},
            )
            actions = res.get("actions") or []
            if actions:
                self.execute(actions)
            elif detected == "online":
                print(f"[{_clock()}] da bao cao {len(items)} acc")
        except Exception as e:
            print(f"[ERR] {e}")
            if detected == "offline" and self.fallback:
                self.local_rejoin()

        # vua rejoin ma van chua vao game -> tu dong doi kieu link khac
        self._retry_joins(now, detected, state)

    def run(self, once: bool = False) -> None:
        while True:
            try:
                self.tick()
            except Exception as e:
                print(f"[ERR] {e}")
            if once:
                return
            # dang nghi ngo disconnect thi hoi nhanh hon de phat hien som
            wait = 3 if self.missing_since is not None else self.interval
            time.sleep(wait)

    # ---------------------------------------------------------- chan doan
    def diagnose(self) -> int:
        print()
        print("=" * 70)
        print(f"  CHAN DOAN PHAT HIEN DISCONNECT")
        print(f"  thiet bi: {self.device} | che do: {self.mode} | "
              f"nguong UDP: {self.udp_threshold} goi/s")
        print("=" * 70)
        problems = []

        # 1. tien trinh
        pid = self.detector.process_pid(self.detect_cmd, self.shell)
        if pid:
            print(f"\n  [OK]   Tien trinh roblox : PID {pid.split()[0]}")
        else:
            print(f"\n  [!!]   Tien trinh roblox : KHONG THAY")
            print(f"         lenh da dung: {self.detect_cmd}")
            if self.backend == "adb":
                print(f"         Kiem tra: adb -s {self.serial or '<serial>'} shell {self.detect_cmd}")
            problems.append("khong thay tien trinh roblox")

        # 2. foreground
        fg = self.detector.foreground_is_roblox(self.shell)
        if fg is True:
            print(f"  [OK]   App dang mo      : roblox")
        elif fg is False:
            print(f"  [..]   App dang mo      : KHONG phai roblox")
            print(f"         (binh thuong neu ban dang o man hinh khac)")
        else:
            print(f"  [--]   App dang mo      : khong kiem tra duoc")
            print(f"         dumpsys can quyen DUMP. Chay qua adb de co quyen nay.")
            print(f"         (khong sao - tool se bo qua buoc nay, van chay duoc)")

        # 3. UDP
        print(f"\n  Dang do luu luong UDP trong {self.udp_window:.1f} giay...")
        a = self.detector.udp_in_datagrams()
        if a is None:
            print(f"  [!!]   Khong doc duoc /proc/net/snmp -> KHONG the phat hien kick")
            if self.backend == "adb":
                print(f"         Dang o che do ADB. Kiem tra ket noi:")
                print(f"           adb devices")
                print(f"         Neu chua noi duoc may nao, doi mode thanh 'local' de chay")
                print(f"         truc tiep tren chinh may Android (qua Termux).")
            else:
                print(f"         May nay khong co /proc/net/snmp (khong phai Android/Linux).")
            problems.append("khong doc duoc bo dem UDP")
        else:
            time.sleep(self.udp_window)
            b = self.detector.udp_in_datagrams()
            if b is None:
                print(f"  [!!]   Lan doc thu 2 that bai")
                problems.append("doc bo dem UDP lan 2 that bai")
            elif b < a:
                print(f"  [..]   Bo dem bi reset giua chung -> bo qua lan nay")
            else:
                rate = (b - a) / self.udp_window
                print(f"  [OK]   UDP den          : {b - a} goi trong {self.udp_window:.1f}s "
                      f"= {rate:.1f} goi/giay")
                if rate >= self.udp_threshold:
                    print(f"         => DANG TRONG GAME (nguong {self.udp_threshold} goi/s)")
                else:
                    print(f"         => KHONG co luu luong game (nguong {self.udp_threshold} goi/s)")
                    print(f"         Neu ban DANG choi ma hien nhu the nay, giam udp_threshold")

        # 4. ket luan
        state, info = self.detect_state()
        print()
        print("-" * 70)
        print(f"  KET LUAN: trang thai = {state.upper()}")
        print(f"            ly do     = {info.get('ly_do')}")
        if state == "in_game":
            print("            -> dang choi. Tool se KHONG rejoin. Dung nhu mong doi.")
        elif state in ("kicked", "app_closed"):
            print("            -> dang disconnect. Tool se rejoin sau grace_seconds.")
        elif state == "background":
            print("            -> app bi dua xuong nen. Tool se KHONG rejoin.")
        else:
            print("            -> khong xac dinh duoc. Tool se KHONG rejoin (an toan).")
        print("-" * 70)

        if problems:
            print("\n  CAN SUA:")
            for p in problems:
                print(f"    - {p}")
            print("\n  Goi y:")
            print("    - Chay qua adb (mode: adb) de co quyen doc day du")
            print("    - Kiem tra lenh detect_cmd tren may that:")
            print(f"        adb shell {self.detect_cmd}")
            return 1
        print("\n  Khong co van de. Tool phat hien disconnect duoc.")
        return 0

    # ---------------------------------------------------------- kiem tra quyen
    def check_access(self) -> int:
        paths = ["/proc/stat", "/proc/meminfo", "/proc/cpuinfo",
                 "/proc/net/snmp", "/proc/net/snmp6",
                 CPU_FREQ_PATH, BATTERY_PATH]
        paths += [p for p, _, _ in GPU_CANDIDATES]
        paths += GPU_TEMP_PATHS

        script = "; ".join(f"echo '@@{p}@@'; ls -l {p} 2>&1 | head -1" for p in paths)
        out = self.shell(script, timeout=30)
        raw_out: dict[str, str] = {}
        current = None
        for line in out.splitlines():
            s = line.strip()
            if s.startswith("@@") and s.endswith("@@") and len(s) > 4:
                current = s[2:-2]
                raw_out[current] = ""
            elif current is not None and s:
                raw_out[current] = s

        vals = self.monitor.read_many(paths)
        ok = missing = denied = 0
        print()
        print(f"Thiet bi: {self.device}  |  che do: {self.mode}")
        print("=" * 74)
        for p in paths:
            val = (vals.get(p) or "").strip().replace("\n", " ")[:44]
            ls = raw_out.get(p, "")
            low = ls.lower()
            if val:
                ok += 1
                tag = "OK    "
            elif "no such file" in low or "cannot access" in low or "not found" in low:
                missing += 1
                tag = "khong co"
            elif "permission denied" in low or "operation not permitted" in low:
                denied += 1
                tag = "CAN ROOT"
            else:
                missing += 1
                tag = "khong co"
            print(f"  [{tag}] {p}")
            if ls:
                print(f"         {ls}")
            if val:
                print(f"         -> {val}")
        print("=" * 74)
        print(f"Doc duoc {ok}/{len(paths)}  |  khong ton tai: {missing}  |  bi chan quyen: {denied}")
        print()
        udp_ok = bool((vals.get("/proc/net/snmp") or "").strip())
        print("  RAM :", "doc duoc, KHONG can root" if vals.get("/proc/meminfo") else "khong doc duoc")
        print("  CPU :", "doc duoc, KHONG can root" if vals.get("/proc/stat") else "khong doc duoc")
        print("  UDP :", "doc duoc, KHONG can root  -> phat hien kick duoc" if udp_ok
              else "KHONG doc duoc -> khong phat hien duoc kick")
        print()
        return 0 if udp_ok else 1


# ============================================================ TIEN ICH
def _run(*args: str, timeout: int = 20) -> tuple[int, str]:
    """Chay 1 lenh khong can shell. Tra ve (returncode, output)."""
    try:
        out = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return out.returncode, (out.stdout or "") + (out.stderr or "")
    except FileNotFoundError:
        return 127, f"khong tim thay lenh: {args[0]}"
    except Exception as e:
        return 1, str(e)


def _clock() -> str:
    return time.strftime("%H:%M:%S")


def _deeplink(acc: dict) -> str:
    # acc co link rieng (private server / link share) -> dung nguyen link do
    jl = (acc.get("join_link") or "").strip()
    if jl:
        return jl
    place = (acc.get("place_id") or "").strip()
    if not place:
        return ""
    link = f"roblox://placeId={place}"
    job = (acc.get("job_id") or "").strip()
    return link + (f"&gameInstanceId={job}" if job else "")


def _weburl(acc: dict) -> str:
    place = (acc.get("place_id") or "").strip()
    return f"https://www.roblox.com/games/{place}?launchmode=play" if place else ""


def load_config(path: Path) -> dict:
    if not path.is_file():
        raise SystemExit(f"Khong tim thay file cau hinh: {path}")
    cfg = json.loads(path.read_text(encoding="utf-8"))
    if not cfg.get("dashboard"):
        raise SystemExit("Thieu tham so bat buoc: dashboard")
    return cfg


# ============================================================ MAIN
def main() -> None:
    ap = argparse.ArgumentParser(description="Rejoin Agent")
    ap.add_argument("--config", default="config.json")
    ap.add_argument("--once", action="store_true", help="chay 1 vong roi thoat")
    ap.add_argument("--stats", action="store_true", help="in RAM/CPU/GPU roi thoat")
    ap.add_argument("--diagnose", action="store_true", help="kiem tra tung bo do phat hien")
    ap.add_argument("--check", action="store_true", help="kiem tra quyen doc file")
    ap.add_argument("--clean", action="store_true", help="don app nen de game muot hon")
    ap.add_argument("--shot", action="store_true", help="thu chup man hinh + luu agent-shot.png")
    args = ap.parse_args()

    cfg = load_config(Path(args.config))
    agent = Agent(cfg)

    if args.diagnose:
        sys.exit(agent.diagnose())
    if args.check:
        sys.exit(agent.check_access())
    if args.clean:
        r = agent.clean_background(quiet=True)
        if r["ok"]:
            print(f"[OK] Da don {r['stopped']}/{r['total']} app nen (bo qua {r['skipped']} app can thiet)")
            if r["stopped"] == 0:
                print("     Khong co app nao can don (may dang sach).")
        else:
            print(f"[!] {r['msg']}")
        return
    if args.shot:
        png = agent.capture_screenshot()
        if png:
            outp = Path("agent-shot.png")
            outp.write_bytes(png)
            print(f"[OK] Da chup man hinh -> {outp.resolve()} ({len(png)//1024} KB)")
            print("     Mo file nay tren may ao de xem — Discord se nhan dung anh nhu the.")
        else:
            print(f"[!] Chup that bai: {agent.shot_note}")
            print("    Nguyen nhan pho bien: may chua root + khong chay che do ADB")
            print("    -> Android CHAN moi app chup man hinh (quyen READ_FRAME_BUFFER).")
        return
    if args.stats:
        print(json.dumps(agent.monitor.snapshot(), indent=2, ensure_ascii=False))
        return

    print(f"[OK] Agent san sang -> {agent.base}")
    print(f"     ban moi: join 3 lop link + don nen + chup anh theo yeu cau web")
    print(f"     thiet bi: {agent.device} | che do: {agent.mode} | "
          f"nguong UDP: {agent.udp_threshold} goi/s | grace: {agent.grace}s")
    if agent.shot_on_event:
        lo, hi = agent.shot_delay
        txt = f"{lo:g}s" if lo == hi else f"{lo:g}-{hi:g}s"
        print(f"     chup anh gui Discord sau: {txt} khi phat hien disconnect")
    agent.run(once=args.once)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nDung agent.")
        sys.exit(0)
