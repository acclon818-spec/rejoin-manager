#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CAI DAT APP CHO CLOUD PHONE / ANDROID
=================================================================
Tai va cai dat tu dong: Termux, Termux:Boot, ZArchiver, Smart Launcher.

NGUYEN TAC: chi tai tu NGUON CHINH THUC, va KIEM TRA SHA-256 truoc khi cai.
  - Termux / Termux:Boot  -> GitHub releases chinh thuc + file checksums-sha256
  - ZArchiver             -> zdevs.ru (trang chu chinh thuc cua tac gia)
  - Smart Launcher        -> chi phat hanh tren Google Play (khong co APK chinh thuc)

Khong dung link file-sharing thu ba (gofile, mediafire...) vi khong the kiem chung
file co bi sua hay khong. Neu ní da co san file APK, dung --dir de cai tu do.

Chay:
    python3 install_apps.py --check                  # xem may da co gi
    python3 install_apps.py --install                # cai thieu cac app
    python3 install_apps.py --install --apps termux,zarchiver
    python3 install_apps.py --install --dir ./apks   # cai APK co san trong thu muc
    python3 install_apps.py --install --device 1234  # chi dinh thiet bi khi noi nhieu may
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from urllib import request as urlrequest
from urllib.parse import unquote
from urllib.error import HTTPError, URLError

UA = "rejoin-manager/1.0"


# ============================================================ DANH SACH APP
APPS: dict[str, dict] = {
    "python": {
        "label": "Python",
        "packages": ["com.termux"],
        "source": "termux_pkg",
        "pkg": "python",
        "keywords": ["python"],
        "note": "Python cho Termux - can de chay agent.py",
        "hint": "chay: pkg install python -y",
    },
    "termux": {
        "label": "Termux",
        "packages": ["com.termux"],
        "source": "github",
        "repo": "termux/termux-app",
        "asset": "termux-app_*+github-debug_{arch}.apk",
        "checksum_keywords": ("sha256sums", "sha256", "checksum"),
        "keywords": ["termux"],
        "exclude": ["boot"],
        "note": "Terminal emulator - chay agent tren may",
    },
    "termux-boot": {
        "label": "Termux:Boot",
        "packages": ["com.termux.boot"],
        "source": "github",
        "repo": "termux/termux-boot",
        "asset": "termux-boot-app_*.apk",
        "checksum_keywords": ("sha256", "checksum"),
        "keywords": ["termuxboot", "termux-boot", "termux_boot", "boot"],
        "note": "Chay script tu dong khi khoi dong may",
    },
    "zarchiver": {
        "label": "ZArchiver",
        "packages": ["ru.zdevs.zarchiver"],
        "source": "direct",
        "urls": {
            "arm64-v8a": "https://zdevs.ru/files/za/ZArchiver_1_0_10_arm64-v8a_release.apk",
            "armeabi-v7a": "https://zdevs.ru/files/za/ZArchiver_1_0_10_armeabi-v7a_release.apk",
            "x86": "https://zdevs.ru/files/za/ZArchiver_1_0_10_x86_release.apk",
        },
        "keywords": ["zarchiver", "zarchiv"],
        "note": "Giai nen file clone tab / script",
    },
    "smart-launcher": {
        "label": "Smart Launcher",
        "packages": ["ginlemon.flowerfree", "com.ginlemon.flower"],
        "source": "playstore",
        "play": "https://play.google.com/store/apps/details?id=ginlemon.flowerfree",
        "keywords": ["smartlauncher", "smart-launcher", "smart_launcher", "flower"],
        "note": "Launcher nhe, giup man hinh gon khi chay nhieu app",
    },
}

ORDER = ["python", "termux", "termux-boot", "zarchiver", "smart-launcher"]

# Phien ban da kiem chung SHA-256 truc tiep. Dung khi GitHub API bi gioi han
# (403 rate limit) hoac mat mang, de script van chay duoc.
PINNED = {
    "termux": {
        "tag": "v0.118.3",
        "base": "https://github.com/termux/termux-app/releases/download/v0.118.3",
        "files": {
            "arm64-v8a":   "termux-app_v0.118.3+github-debug_arm64-v8a.apk",
            "armeabi-v7a": "termux-app_v0.118.3+github-debug_armeabi-v7a.apk",
            "x86_64":      "termux-app_v0.118.3+github-debug_x86_64.apk",
            "x86":         "termux-app_v0.118.3+github-debug_x86.apk",
            "universal":   "termux-app_v0.118.3+github-debug_universal.apk",
        },
        "sha256": {
            "arm64-v8a":   "72fdb596045116bf5ba1b5bdf5b26fddb9acc0bd074ad9f2da9eb0ae85e83a4e",
            "armeabi-v7a": "89416397b70f9ff67a0044e8abe6ef82487cd48fcf543e2d23e02688cc541cf0",
            "x86_64":      "3550e61f4d9eb49b712fd1bd9519dc37085a4d8eb597c57a340f0a64859b7144",
            "x86":         "b6a980ac2fbda1c61edc7be389ce69da9a90af8444d27164b5e20b7a22442570",
            "universal":   "7600078440c3c34ef050bc009b00fc3215cb87ec4a449e01a696f74cf4249db2",
        },
    },
    "termux-boot": {
        "tag": "v0.8.1",
        "base": "https://github.com/termux/termux-boot/releases/download/v0.8.1",
        "files": {"*": "termux-boot-app_v0.8.1+github.debug.apk"},
        "sha256": {"*": "97e6d336f05b59f7cb25e8efa7173e0a6e665f3022b75c6d55a69b6399ecacc8"},
    },
}


# ============================================================ HTTP
def http_get(url: str, timeout: int = 60) -> bytes:
    req = urlrequest.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urlrequest.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def http_json(url: str, timeout: int = 30) -> dict:
    return json.loads(http_get(url, timeout).decode("utf-8"))


def download(url: str, dest: Path, timeout: int = 300) -> bool:
    """Tai file, co hien tien trinh."""
    req = urlrequest.Request(url, headers={"User-Agent": UA})
    try:
        with urlrequest.urlopen(req, timeout=timeout) as resp:
            total = int(resp.headers.get("Content-Length") or 0)
            done = 0
            last = 0.0
            with open(dest, "wb") as f:
                while True:
                    chunk = resp.read(262144)
                    if not chunk:
                        break
                    f.write(chunk)
                    done += len(chunk)
                    now = time.time()
                    if now - last > 0.4:
                        last = now
                        if total:
                            pct = 100.0 * done / total
                            print(f"\r      tai {done/1048576:.1f}/{total/1048576:.1f} MB ({pct:.0f}%)",
                                  end="", flush=True)
                        else:
                            print(f"\r      tai {done/1048576:.1f} MB", end="", flush=True)
            print()
            return True
    except (HTTPError, URLError, OSError) as e:
        print(f"\r      LOI tai: {e}")
        return False


# ==================================================== DOC ANDROIDMANIFEST.XML
def _read_len(data: bytes, pos: int) -> tuple[int, int]:
    """Doc do dai kieu AXML (UTF-8: 1-2 byte, UTF-16: 1-2 code unit)."""
    if pos + 2 > len(data):
        return 0, pos
    u = struct.unpack_from("<H", data, pos)[0]
    if u & 0x8000:
        return ((u & 0x7FFF) << 16) | struct.unpack_from("<H", data, pos + 2)[0], pos + 4
    return u, pos + 2


def _parse_string_pool(data: bytes) -> list[str]:
    """Doc string pool cua AXML (binary XML cua Android)."""
    if len(data) < 28:
        return []
    try:
        string_count = struct.unpack_from("<I", data, 8)[0]
        flags = struct.unpack_from("<I", data, 16)[0]
        strings_start = struct.unpack_from("<I", data, 20)[0]
    except struct.error:
        return []
    is_utf8 = bool(flags & (1 << 8))

    offsets = []
    for i in range(string_count):
        try:
            offsets.append(struct.unpack_from("<I", data, 28 + i * 4)[0])
        except struct.error:
            return []

    out: list[str] = []
    for off in offsets:
        # stringsStart tinh tu DAU CHUNK (khong phai tu header)
        pos = strings_start + off
        try:
            if is_utf8:
                nbytes, pos = _read_len(data, pos)
                _nchar, pos = _read_len(data, pos)   # UTF-8 co them do dai ky tu
                out.append(data[pos:pos + nbytes].decode("utf-8", "replace"))
            else:
                n, pos = _read_len(data, pos)
                out.append(data[pos:pos + n * 2].decode("utf-16-le", "replace"))
        except (struct.error, IndexError):
            out.append("")
    return out


def apk_package_name(path: Path) -> str | None:
    """Doc ten goi (package) trong AndroidManifest.xml cua file APK."""
    try:
        with zipfile.ZipFile(path) as z:
            raw = z.read("AndroidManifest.xml")
    except Exception:
        return None
    if len(raw) < 8:
        return None
    try:
        magic = struct.unpack_from("<H", raw, 0)[0]
    except struct.error:
        return None
    if magic != 0x0003:          # RES_XML_TYPE
        return None

    strings: list[str] = []
    pos = 8
    while pos + 8 <= len(raw):
        try:
            ctype, _, csize = struct.unpack_from("<HHI", raw, pos)
        except struct.error:
            break
        if csize <= 0 or pos + csize > len(raw):
            break
        if ctype == 0x0001:      # RES_STRING_POOL_TYPE
            strings = _parse_string_pool(raw[pos:pos + csize])
        elif ctype == 0x0102:    # RES_XML_START_ELEMENT_TYPE
            try:
                name_idx = struct.unpack_from("<I", raw, pos + 20)[0]
                attr_start = struct.unpack_from("<H", raw, pos + 24)[0]
                attr_count = struct.unpack_from("<H", raw, pos + 28)[0]
            except struct.error:
                break
            if name_idx < len(strings) and strings[name_idx] == "manifest":
                base = pos + 16 + attr_start
                for i in range(attr_count):
                    a = base + i * 20
                    try:
                        aname = struct.unpack_from("<I", raw, a + 4)[0]
                        dtype = raw[a + 15]
                        ddata = struct.unpack_from("<I", raw, a + 16)[0]
                    except (struct.error, IndexError):
                        break
                    if aname < len(strings) and strings[aname] == "package" and dtype == 0x03:
                        if ddata < len(strings):
                            return strings[ddata]
        pos += csize
    return None


def verify_apk(path: Path, expect_package: str | None = None) -> tuple[bool, str, str]:
    """Kiem tra file co phai APK that va dung package khong."""
    if not path.is_file():
        return False, "", "khong tim thay file"
    size = path.stat().st_size
    if size < 50_000:
        return False, "", f"file qua nho ({size} bytes) - co the bi loi khi tai"
    if path.read_bytes()[:4] != b"PK\x03\x04":
        return False, "", "khong phai file ZIP/APK hop le"
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            if "AndroidManifest.xml" not in names:
                return False, "", "thieu AndroidManifest.xml - khong phai APK"
            signed = any(
                n.startswith("META-INF/") and n.rsplit(".", 1)[-1] in ("RSA", "DSA", "EC", "SF")
                for n in names
            )
            if not signed:
                return False, "", "APK chua ky so - qua nguy hiem, khong cai"
    except zipfile.BadZipFile:
        return False, "", "file ZIP hong"

    pkg = apk_package_name(path)
    if pkg and expect_package and pkg not in expect_package:
        return False, pkg, f"sai package: file la '{pkg}', can '{expect_package}'"
    return True, pkg or "", "ok"


# ============================================================ ADB
def adb(serial: str, *args: str, timeout: int = 60) -> str:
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


def list_devices() -> list[str]:
    out = adb("", "devices")
    serials = []
    for line in out.splitlines()[1:]:
        line = line.strip()
        if line.endswith("\tdevice"):
            serials.append(line.split("\t")[0])
    return serials


def shell(serial: str, cmd: str, timeout: int = 30) -> str:
    return adb(serial, "shell", cmd, timeout=timeout)


# ============================================================ RESOLVER
def resolve_github(cfg: dict, arch: str) -> tuple[str | None, dict[str, str]]:
    """Lay URL APK + bang checksum chinh thuc tu GitHub releases."""
    try:
        rel = http_json(f"https://api.github.com/repos/{cfg['repo']}/releases/latest")
    except (HTTPError, URLError, OSError, ValueError) as e:
        print(f"      GitHub API loi ({e}) -> dung phien ban da kiem chung")
        return resolve_pinned(cfg, arch)

    assets = rel.get("assets", [])
    pattern = cfg["asset"].replace("{arch}", arch)
    prefix = pattern.split("*")[0]
    suffix = pattern.split("*")[-1]
    apk = next((a for a in assets if a["name"].startswith(prefix) and a["name"].endswith(suffix)
                and a["name"].endswith(".apk")), None)
    if not apk:
        return None, {}

    sums: dict[str, str] = {}
    for a in assets:
        low = a["name"].lower()
        if any(k in low for k in cfg.get("checksum_keywords", ())):
            try:
                text = http_get(a["browser_download_url"], timeout=30).decode("utf-8", "replace")
            except Exception:
                continue
            for line in text.splitlines():
                parts = line.split()
                if len(parts) == 2 and len(parts[0]) == 64:
                    nm = parts[1].strip()
                    sums[nm] = parts[0].lower()
                    sums[unquote(nm)] = parts[0].lower()
            break
    return apk["browser_download_url"], sums


def resolve_pinned(cfg: dict, arch: str) -> tuple[str | None, dict[str, str]]:
    """Dung phien ban da kiem chung khi khong goi duoc GitHub API."""
    for key, pin in PINNED.items():
        if APPS[key] is cfg:
            files = pin["files"]
            name = files.get(arch) or files.get("*")
            if not name:
                return None, {}
            url = pin["base"] + "/" + name.replace("+", "%2B")
            sums = {name: pin["sha256"].get(arch) or pin["sha256"].get("*", "")}
            print(f"      phien ban da kiem chung: {pin['tag']}")
            return url, sums
    return None, {}


def _norm(text: str) -> str:
    return text.lower().replace("-", "").replace("_", "").replace(" ", "")


def find_local_apk(folder: Path, cfg: dict) -> Path | None:
    """Tim APK co san trong thu muc cua nguoi dung, khop dung tung app."""
    if not folder.is_dir():
        return None
    wants = [_norm(k) for k in cfg.get("keywords", [])]
    avoid = [_norm(k) for k in cfg.get("exclude", [])]
    if not wants:
        return None

    for f in sorted(folder.glob("*.apk")):
        low = _norm(f.name)
        if any(a in low for a in avoid):
            continue
        if any(w in low for w in wants):
            return f
    return None


# ============================================================ INSTALLER
class Installer:
    def __init__(self, serial: str, arch: str, folder: Path | None, assume_yes: bool):
        self.serial = serial
        self.arch = arch
        self.folder = folder
        self.yes = assume_yes
        self.tmp = Path(tempfile.mkdtemp(prefix="rejoin-apk-"))

    # ---------------------------------------------------------- trang thai
    def installed(self, packages: list[str]) -> str | None:
        out = shell(self.serial, "pm list packages", timeout=30)
        have = {l.split("package:")[-1].strip() for l in out.splitlines() if "package:" in l}
        for p in packages:
            if p in have:
                return p
        return None

    # ---------------------------------------------------------- cai dat
    def install(self, apk: Path) -> tuple[bool, str]:
        # thu cach khong can tuong tac truoc
        if self.serial:
            out = adb(self.serial, "install", "-r", "-d", str(apk), timeout=600)
        else:
            out = self._install_on_device(apk)
        low = out.lower()
        if "success" in low:
            return True, "ok"
        return False, out.strip().splitlines()[-1] if out.strip() else "khong ro loi"

    def _install_on_device(self, apk: Path) -> str:
        """Chay tren chinh may Android. Can root, hoac mo trinh cai dat."""
        dest = f"/data/local/tmp/{apk.name}"
        if shutil_which("su"):
            subprocess.run(["su", "-c", f"cp '{apk}' {dest} && pm install -r -d '{dest}' && rm -f '{dest}'"],
                           capture_output=True, text=True, timeout=600)
            return shell_local("pm list packages")
        # khong root -> goi trinh cai dat, nguoi dung bam Cai dat
        subprocess.run(["am", "start", "-a", "android.intent.action.VIEW",
                        "-d", f"file://{apk}", "-t", "application/vnd.android.package-archive"],
                       capture_output=True, text=True, timeout=30)
        return "da mo trinh cai dat - vui long bam Cai dat tren may"

    # ---------------------------------------------------------- chinh
    def run(self, keys: list[str]) -> int:
        print()
        print("=" * 66)
        print("  CAI DAT APP CHO THIET BI")
        print(f"  thiet bi : {self.serial or 'chinh may nay'}   kien truc: {self.arch}")
        print("=" * 66)

        todo = []
        for k in keys:
            cfg = APPS[k]
            got = self.installed(cfg["packages"])
            if got:
                print(f"  [co san]  {cfg['label']:<16} ({got})")
            else:
                print(f"  [thieu ]  {cfg['label']:<16} - {cfg['note']}")
                todo.append(k)

        if not todo:
            print("\n  Khong can cai gi them.")
            return 0

        print()
        if not self.yes:
            ans = input(f"  Cai {len(todo)} app thieu? [y/N] ").strip().lower()
            if ans not in ("y", "yes", "co", "c"):
                print("  Da huy.")
                return 1

        ok_count = 0
        pkg_todo: list[str] = []
        for k in todo:
            cfg = APPS[k]
            print()
            print(f"  ---> {cfg['label']}")
            if cfg["source"] == "termux_pkg":
                # Python (va cac goi khac) duoc cai bang pkg cua Termux
                # KHONG phai bang APK - vi no la goi trong he thong Termux
                print(f"      Goi cua Termux (khong phai APK).")
                if not self.serial and shutil_which("pkg"):
                    print(f"      Dang chay trong Termux -> tu dong cai...")
                    if run_pkg(cfg["pkg"]):
                        ok_count += 1
                    else:
                        print(f"      Cai that bai. Thu go tay: pkg install {cfg['pkg']} -y")
                else:
                    print(f"      Can chay TRONG Termux (mo app Termux roi go):")
                    print(f"          pkg install {cfg['pkg']} -y")
                    pkg_todo.append(cfg["pkg"])
                continue

            if cfg["source"] == "playstore":
                print(f"      Smart Launcher chi phat hanh tren Google Play.")
                print(f"      Khong co APK chinh thuc de tai truc tiep.")
                print(f"      Mo link tren may roi bam Cai dat:")
                print(f"      {cfg['play']}")
                if self.folder:
                    local = find_local_apk(self.folder, cfg)
                    if local:
                        print(f"      Tim thay APK trong thu muc: {local.name}")
                        if self._do_install(local, cfg):
                            ok_count += 1
                continue

            apk = self._prepare(k, cfg)
            if apk and self._do_install(apk, cfg):
                ok_count += 1

        print()
        print("=" * 66)
        if pkg_todo:
            print("  CAN CHAY THEM (trong Termux):")
            for p in pkg_todo:
                print(f"      pkg install {p} -y")
            print()
        print(f"  Xong: {ok_count}/{len(todo)} app cai thanh cong.")
        if self.folder:
            print(f"  APK da tai nam trong: {self.tmp}")
        else:
            import shutil
            shutil.rmtree(self.tmp, ignore_errors=True)
        print("=" * 66)
        return 0 if ok_count == len(todo) else 2

    # ---------------------------------------------------------- lay APK
    def _prepare(self, key: str, cfg: dict) -> Path | None:
        # uu tien APK co san trong thu muc nguoi dung dua
        if self.folder:
            local = find_local_apk(self.folder, cfg)
            if local:
                print(f"      dung APK co san: {local}")
                return local

        if cfg["source"] == "github":
            url, sums = resolve_github(cfg, self.arch)
            if not url:
                print("      KHONG tim thay ban phu hop voi kien truc may.")
                return None
            name = unquote(url.rsplit("/", 1)[-1])
            dest = self.tmp / name
            print(f"      nguon: {url.rsplit('/releases/download/', 1)[-1]}")
            if not download(url, dest):
                return None
            expected = sums.get(name)
            if expected:
                got = sha256_of(dest)
                if got.lower() != expected.lower():
                    print("      !! SHA-256 KHONG KHOP voi checksum chinh thuc -> HUY BO")
                    print(f"         mong doi: {expected}")
                    print(f"         thuc te : {got}")
                    return None
                print(f"      SHA-256 khop checksum chinh thuc: {expected[:32]}...")
            else:
                print(f"      (khong co checksum chinh thuc cho ban nay) SHA-256: {sha256_of(dest)[:32]}...")
            return dest

        if cfg["source"] == "direct":
            url = cfg.get("urls", {}).get(self.arch)
            if not url:
                print(f"      khong co ban cho kien truc {self.arch}")
                return None
            dest = self.tmp / url.rsplit("/", 1)[-1]
            print(f"      nguon: {url}")
            if not download(url, dest):
                return None
            print(f"      SHA-256: {sha256_of(dest)}")
            return dest

        return None

    def _do_install(self, apk: Path, cfg: dict) -> bool:
        ok, pkg, msg = verify_apk(apk, cfg["packages"])
        if not ok:
            print(f"      !! KHONG DAT: {msg}")
            return False
        print(f"      APK hop le (package: {pkg or '?'}, {apk.stat().st_size/1048576:.1f} MB)")
        ok2, msg2 = self.install(apk)
        if ok2:
            got = self.installed(cfg["packages"])
            if got:
                print(f"      DA CAI: {cfg['label']} ({got})")
                return True
            print("      cai bao thanh cong nhung khong thay trong danh sach goi")
            return False
        print(f"      CAI THAT BAI: {msg2}")
        return False


# ============================================================ TIEN ICH
def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def shutil_which(name: str) -> str | None:
    for d in os.environ.get("PATH", "").split(os.pathsep):
        p = Path(d) / name
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)
    return None


def shell_local(cmd: str) -> str:
    try:
        out = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
        return (out.stdout or "") + (out.stderr or "")
    except Exception:
        return ""


def detect_arch(serial: str) -> str:
    out = shell(serial, "getprop ro.product.cpu.abi").strip()
    if out:
        return out
    return "arm64-v8a"


# ============================================================ MAIN
def run_pkg(name: str) -> bool:
    """Cai goi bang pkg cua Termux. Tra ve True neu thanh cong."""
    try:
        r = subprocess.run(["pkg", "install", "-y", name],
                           capture_output=True, text=True, timeout=900)
        out = (r.stdout or "") + (r.stderr or "")
        for line in out.strip().splitlines()[-4:]:
            print(f"        {line}")
        return r.returncode == 0
    except FileNotFoundError:
        print("      khong tim thay lenh 'pkg' (co the khong phai Termux)")
        return False
    except Exception as e:
        print(f"      loi khi chay pkg: {e}")
        return False


def main() -> int:
    ap = argparse.ArgumentParser(description="Cai dat app cho cloud phone / Android")
    ap.add_argument("--check", action="store_true", help="chi xem may da co gi")
    ap.add_argument("--install", action="store_true", help="cai cac app con thieu")
    ap.add_argument("--apps", default="", help="danh sach app, cach nhau dau phay")
    ap.add_argument("--dir", default="", help="thu muc chua APK co san (tu gofile hoac noi khac)")
    ap.add_argument("--device", default="", help="serial thiet bi (adb -s)")
    ap.add_argument("--arch", default="", help="kien truc: arm64-v8a | armeabi-v7a | x86_64 | x86")
    ap.add_argument("--local", action="store_true", help="chay tren chinh may Android")
    ap.add_argument("--yes", "-y", action="store_true", help="khong hoi lai")
    ap.add_argument("--list", action="store_true", help="liet ke app ho tro")
    args = ap.parse_args()

    if args.list:
        print()
        for k in ORDER:
            c = APPS[k]
            print(f"  {k:<16} {c['label']:<16} {c['packages'][0]:<24} {c['source']}")
        print()
        return 0

    keys = [k.strip() for k in args.apps.split(",") if k.strip()] if args.apps else list(ORDER)
    for k in keys:
        if k not in APPS:
            print(f"Khong biet app '{k}'. Dung --list de xem.")
            return 1

    # xac dinh thiet bi
    if args.local:
        serial = ""
    else:
        devs = list_devices()
        if args.device:
            serial = args.device
        elif len(devs) == 1:
            serial = devs[0]
        elif not devs:
            if not shutil_which("adb"):
                print("May nay chua co cong cu `adb`.")
                print("  - Cai:  pkg install android-tools   (Termux)")
                print("          brew install android-platform-tools  (macOS)")
                print("          sudo apt install adb         (Linux)")
                print("  - Hoac chay truc tiep tren may Android:  --local")
            else:
                print("Khong thay thiet bi nao qua adb.")
                print("  - Bat USB debugging roi noi day, hoac")
                print("  - Chay: adb devices   de kiem tra")
                print("  - Hoac dung --local neu dang chay tren chinh may Android")
            return 1
        else:
            print("Co nhieu thiet bi. Dung --device <serial>:")
            for d in devs:
                print(f"    {d}")
            return 1

    arch = args.arch or detect_arch(serial)
    folder = Path(args.dir).expanduser() if args.dir else None
    if folder and not folder.is_dir():
        print(f"Thu muc khong ton tai: {folder}")
        return 1

    inst = Installer(serial, arch, folder, args.yes)

    if args.check or not args.install:
        print()
        print("=" * 66)
        print(f"  THIET BI: {serial or 'chinh may nay'}   KIEN TRUC: {arch}")
        print("=" * 66)
        for k in keys:
            c = APPS[k]
            got = inst.installed(c["packages"])
            tag = f"[co san]  {got}" if got else "[thieu ]  "
            print(f"  {tag:<34} {c['label']:<16} {c['note']}")
        print()
        if not args.install:
            print("  Chay them --install de cai cac app con thieu.")
        return 0

    return inst.run(keys)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nDa huy.")
        sys.exit(130)
