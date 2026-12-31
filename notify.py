#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
THONG BAO DISCORD CO ANH
=================================================================
Tu sinh the trang thai dang PNG (bang Python thuan, khong can PIL/Pillow)
roi gui kem vao Discord webhook duoi dang tep dinh kem.

Dung duoc ca khi:
  - canh bao acc bi disconnect / tu dong rejoin
  - thiet bi qua nhiet, RAM day, CPU cao
  - gui anh chup man hinh thiet bi kem theo

Chi dung thu vien chuan cua Python.
"""

from __future__ import annotations

import json
import secrets
import struct
import time
import zlib
from pathlib import Path
from typing import Iterable
from urllib import request as urlrequest
from urllib.error import HTTPError, URLError

UA = "rejoin-manager/1.0"

# ============================================================ MAU SAC
COLORS = {
    "rejoin":      0xF59E0B,
    "auto_rejoin": 0x38BDF8,
    "offline":     0xEF4444,
    "online":      0x22C55E,
    "device_hot":  0xEF4444,
    "info":        0x8B9BAB,
}

HEX = {
    "rejoin":      (245, 158, 11),
    "auto_rejoin": (56, 189, 248),
    "offline":     (239, 68, 68),
    "online":      (34, 197, 94),
    "device_hot":  (239, 68, 68),
    "info":        (139, 155, 171),
}

# ============================================================ FONT 5x7
_FONT = {
    " ": [0, 0, 0, 0, 0, 0, 0],
    "A": [0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
    "B": [0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E],
    "C": [0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E],
    "D": [0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E],
    "E": [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F],
    "F": [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10],
    "G": [0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0E],
    "H": [0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
    "I": [0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E],
    "J": [0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C],
    "K": [0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11],
    "L": [0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F],
    "M": [0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11],
    "N": [0x11, 0x19, 0x19, 0x15, 0x13, 0x13, 0x11],
    "O": [0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
    "P": [0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10],
    "Q": [0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D],
    "R": [0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11],
    "S": [0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E],
    "T": [0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04],
    "U": [0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
    "V": [0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04],
    "W": [0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11],
    "X": [0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11],
    "Y": [0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04],
    "Z": [0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F],
    "0": [0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E],
    "1": [0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E],
    "2": [0x0E, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1F],
    "3": [0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E],
    "4": [0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02],
    "5": [0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E],
    "6": [0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E],
    "7": [0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08],
    "8": [0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E],
    "9": [0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C],
    ":": [0, 0x0C, 0x0C, 0, 0x0C, 0x0C, 0],
    ".": [0, 0, 0, 0, 0, 0x0C, 0x0C],
    ",": [0, 0, 0, 0, 0x0C, 0x04, 0x08],
    "-": [0, 0, 0, 0x1F, 0, 0, 0],
    "_": [0, 0, 0, 0, 0, 0, 0x1F],
    "/": [0x01, 0x01, 0x02, 0x04, 0x08, 0x10, 0x10],
    "\\": [0x10, 0x10, 0x08, 0x04, 0x02, 0x01, 0x01],
    "%": [0x11, 0x12, 0x02, 0x04, 0x08, 0x09, 0x11],
    "+": [0, 0x04, 0x04, 0x1F, 0x04, 0x04, 0],
    "=": [0, 0, 0x1F, 0, 0x1F, 0, 0],
    "!": [0x04, 0x04, 0x04, 0x04, 0x04, 0, 0x04],
    "?": [0x0E, 0x11, 0x01, 0x02, 0x04, 0, 0x04],
    "(": [0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02],
    ")": [0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08],
    "#": [0x0A, 0x1F, 0x0A, 0x0A, 0x1F, 0x0A, 0x0A],
    "@": [0x0E, 0x11, 0x17, 0x15, 0x17, 0x10, 0x0E],
    "'": [0x04, 0x04, 0, 0, 0, 0, 0],
    "*": [0, 0x15, 0x0E, 0x1F, 0x0E, 0x15, 0],
    "|": [0x04, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04],
    ">": [0x08, 0x04, 0x02, 0x01, 0x02, 0x04, 0x08],
    "<": [0x02, 0x04, 0x08, 0x10, 0x08, 0x04, 0x02],
    "[": [0x0E, 0x08, 0x08, 0x08, 0x08, 0x08, 0x0E],
    "]": [0x0E, 0x02, 0x02, 0x02, 0x02, 0x02, 0x0E],
}

# Bo dau tieng Viet de ve duoc bang font 5x7 (chi dung cho ANH, khong dung cho embed)
_BASE_MAP = {
    "a": "ăắằẳẵặâấầẩẫậáàảãạ",
    "e": "êếềểễệéèẻẽẹ",
    "i": "íìỉĩị",
    "o": "ôốồổỗộơớờởỡợóòỏõọ",
    "u": "ưứừửữựúùủũụ",
    "y": "ýỳỷỹỵ",
    "d": "đ",
}
_VN_MAP: dict[int, str] = {}
for _base, _vars in _BASE_MAP.items():
    for _ch in _vars:
        _VN_MAP[ord(_ch)] = _base
        _VN_MAP[ord(_ch.upper())] = _base.upper()
_VN = str.maketrans(_VN_MAP)


def ascii_only(text: str) -> str:
    """(legacy) Bo dau tieng Viet + chuyen thanh chu in."""
    text = (text or "").translate(_VN).upper()
    return "".join(c if c in _FONT else "?" for c in text)


# ============================================================ DAU TIENG VIET tren anh
# Ghep dau bang NFD: 'ề' -> 'E' + ^ (U+0302) + ` (U+0300)
# Khung ky tu cao 12 hang: dau ngoai (0-1) | dau trong (2-3) | chu (4-10) | duoi (11)
import unicodedata as _ud

_MARKS = {
    # ten: (cac hang bitmap 5 bit, y-offset, ghi de)
    "\u0300": ([0x08, 0x04], 1, False),   # huyen `   (vuong \)
    "\u0301": ([0x04, 0x08], 1, False),   # sac ´     (cheo /)
    "\u0309": ([0x0C, 0x04], 1, False),   # hoi ?     (moc)
    "\u0303": ([0x0A, 0x15], 1, False),   # nga ~     (song)
    "\u0302": ([0x04, 0x0A], 2, False),   # mu ^      (â ê ô)
    "\u0306": ([0x0E, 0x11], 2, False),   # breve (   (ă)
    "\u031b": ([0x02, 0x01], 3, True),    # moc o/ư   (canh giua, phai chu)
    "\u0323": ([0x04], 11, False),        # nang .    (duoi chu)
}
_CELL_H = 12   # chieu cao khung ky tu tren anh
_BASE_Y = 4    # chu bat dau tu hang 4

# Đ / đ : D them gach ngang giua
_FONT["\u0110"] = [0x1E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x1E]
_FONT["\u0111"] = _FONT["\u0110"]


def _card_prepare(text: str) -> str:
    """Chuan bi chu de ve: in hoa + NFD (tach dau ra thanh ky tu rieng)."""
    return _ud.normalize("NFD", (text or "")).upper()


# ============================================================ PNG
def _png_chunk(kind: bytes, data: bytes) -> bytes:
    out = struct.pack(">I", len(data)) + kind + data
    return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def encode_png(width: int, height: int, rgb: bytes) -> bytes:
    """Nen anh thanh PNG. rgb = bytes theo thu tu hang ngang."""
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)                       # filter type 0
        raw += rgb[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)   # 8-bit RGB
    return (b"\x89PNG\r\n\x1a\n"
            + _png_chunk(b"IHDR", ihdr)
            + _png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + _png_chunk(b"IEND", b""))


class Canvas:
    """Anh RGB don gian de ve chu va hinh."""

    def __init__(self, width: int, height: int, bg=(17, 24, 35)):
        self.w = width
        self.h = height
        self.px = bytearray(bytes(bg) * (width * height))

    def set(self, x: int, y: int, color) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x: int, y: int, w: int, h: int, color) -> None:
        for yy in range(max(0, y), min(self.h, y + h)):
            base = (yy * self.w + max(0, x)) * 3
            n = min(w, self.w - max(0, x))
            if n > 0:
                self.px[base:base + n * 3] = bytes(color) * n

    def hline(self, x: int, y: int, w: int, color) -> None:
        self.rect(x, y, w, 1, color)

    def text(self, x: int, y: int, msg: str, color=(230, 237, 243), scale: int = 1) -> int:
        """Ve chu font 5x7 HO TRO DAU TIENG VIET (ghep dau NFD). Tra ve x ke tiep."""
        msg = _card_prepare(msg)
        cx = x
        last_cx = x   # vi tri ky tu truoc -> dau ghep vao day
        for ch in msg:
            mark = _MARKS.get(ch)
            if mark is not None:
                rows, yoff, _over = mark
                mx = last_cx + (4 * scale if ch == "\u031b" else 0)  # moc o/ư ve canh phai
                for row, bits in enumerate(rows):
                    for col in range(5):
                        if bits & (1 << (4 - col)):
                            self.rect(mx + col * scale, y + (yoff + row) * scale, scale, scale, color)
                continue  # dau khong chiem cho ngang
            glyph = _FONT.get(ch) or _FONT.get(ch.upper())
            if glyph is None:
                glyph = _FONT["?"]
            for row, bits in enumerate(glyph):
                for col in range(5):
                    if bits & (1 << (4 - col)):
                        self.rect(cx + col * scale, y + (_BASE_Y + row) * scale, scale, scale, color)
            last_cx = cx
            cx += 6 * scale
        return cx

    def text_width(self, msg: str, scale: int = 1) -> int:
        return len(_card_prepare(msg)) * 6 * scale

    def to_png(self) -> bytes:
        return encode_png(self.w, self.h, bytes(self.px))


# ============================================================ THE TRANG THAI
def render_card(title: str, subtitle: str = "", rows: Iterable[tuple[str, str]] = (),
                color: tuple[int, int, int] = (56, 189, 248),
                footer: str = "") -> bytes:
    """Sinh the trang thai dang PNG."""
    rows = list(rows)
    width = 620
    pad = 22
    title_scale = 2
    body_scale = 1

    height = pad                       # tran
    height += _CELL_H * title_scale + 8      # tieu de
    if subtitle:
        height += 14
    if rows:
        height += 8
        height += len(rows) * 17
    height += 10
    if footer:
        height += 14
    height += pad

    bg = (17, 24, 35)
    panel = (22, 32, 44)
    c = Canvas(width, height, bg)

    # thanh mau ben trai
    c.rect(0, 0, 7, height, color)
    # khung noi dung
    c.rect(7, 0, width - 7, height, panel)
    # duong ke tren/duoi
    c.hline(7, 0, width - 7, (31, 44, 58))

    y = pad
    # tieu de
    c.text(pad + 10, y, title, (230, 237, 243), title_scale)
    y += _CELL_H * title_scale + 8

    if subtitle:
        c.text(pad + 10, y, subtitle, (160, 178, 196), body_scale)
        y += 14

    if rows:
        y += 4
        c.hline(pad + 10, y, width - pad * 2 - 20, (31, 44, 58))
        y += 6
        for label, value in rows:
            lab = label
            val = value
            c.text(pad + 10, y, lab, (125, 143, 163), body_scale)
            vx = width - pad - 10 - c.text_width(val, body_scale)
            if vx < pad + 10 + c.text_width(lab, body_scale) + 12:
                vx = pad + 10 + c.text_width(lab, body_scale) + 12
            c.text(vx, y, val, (230, 237, 243), body_scale)
            y += 17

    if footer:
        y += 4
        c.hline(pad + 10, y, width - pad * 2 - 20, (31, 44, 58))
        y += 6
        c.text(pad + 10, y, footer, (95, 114, 133), body_scale)

    return c.to_png()


# ============================================================ DISCORD
def post_webhook(webhook: str, payload: dict, files: list[tuple[str, bytes, str]] | None = None,
                 timeout: int = 25) -> tuple[bool, str]:
    """Gui tin nhan den Discord webhook, co the kem tep dinh kem."""
    boundary = "----rejoin" + secrets.token_hex(12)
    body = bytearray()

    for key, value in payload.items():
        if not isinstance(value, str):
            value = json.dumps(value, ensure_ascii=False)
        body += f"--{boundary}\r\n".encode()
        body += f'Content-Disposition: form-data; name="{key}"\r\n\r\n'.encode()
        body += value.encode("utf-8") + b"\r\n"

    for idx, (field, data, ctype) in enumerate(files or []):
        body += f"--{boundary}\r\n".encode()
        body += (f'Content-Disposition: form-data; name="{field}"; '
                 f'filename="{field.split("[")[-1].rstrip("]") or "image"}.png"\r\n').encode()
        body += f"Content-Type: {ctype}\r\n\r\n".encode()
        body += data + b"\r\n"

    body += f"--{boundary}--\r\n".encode()

    req = urlrequest.Request(webhook, data=bytes(body), method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    req.add_header("User-Agent", UA)
    req.add_header("Accept", "application/json")
    try:
        with urlrequest.urlopen(req, timeout=timeout) as resp:
            return True, resp.read().decode("utf-8", "replace")[:200]
    except HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:300]
        return False, f"HTTP {e.code}: {detail}"
    except (URLError, OSError) as e:
        return False, f"khong gui duoc: {e}"


def send(webhook: str, event: str, title: str, subtitle: str = "",
         rows: Iterable[tuple[str, str]] = (), screenshot: bytes | None = None,
         username: str = "Rejoin Manager", note: str = "") -> tuple[bool, str]:
    """Gui thong bao Discord kem the trang thai PNG."""
    color = COLORS.get(event, COLORS["info"])
    rgb = HEX.get(event, HEX["info"])
    footer = time.strftime("%H:%M:%S  %d/%m/%Y")

    card = render_card(title, subtitle, rows, rgb, footer)

    files: list[tuple[str, bytes, str]] = [("file", card, "image/png")]
    image_ref = "attachment://file.png"

    if screenshot:
        files.append(("screenshot", screenshot, "image/png"))
        image_ref = "attachment://screenshot.png"

    # Discord ho tro day du Unicode -> GIU NGUYEN tieng Viet co dau.
    # Chi co tam anh PNG moi can chuyen sang chu in khong dau (do font 5x7).
    embed = {
        "title": (title or "")[:256],
        "color": color,
        "image": {"url": image_ref},
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
        "footer": {"text": "Rejoin Manager"},
    }
    if subtitle:
        embed["description"] = (subtitle or "")[:4096]
    fields = [
        {"name": (k or "-")[:256], "value": (v or "-")[:1024], "inline": True}
        for k, v in list(rows)[:20]
    ]
    if not screenshot and note:
        # khong co anh man hinh -> noi ro ly do ngay trong tin de tu chan doan
        fields.append({"name": "Ảnh màn hình",
                       "value": ("❌ " + note)[:1024], "inline": False})
    if fields:
        embed["fields"] = fields
    payload = {"username": username, "embeds": [embed]}
    return post_webhook(webhook, {"payload_json": payload}, files)


def send_test(webhook: str) -> tuple[bool, str]:
    """Gui tin nhan thu nghiem."""
    return send(
        webhook,
        "online",
        "Rejoin Manager đã kết nối",
        "Thông báo hình ảnh đã sẵn sàng",
        [("Trạng thái", "Hoạt động"), ("Loại", "Thử nghiệm"), ("Ảnh", "Có thể đính kèm")],
    )
