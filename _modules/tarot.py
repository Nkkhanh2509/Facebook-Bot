
from __future__ import annotations

import os
import random
import time
from io import BytesIO
from typing import Any

import requests
from PIL import Image, ImageDraw, ImageFont

from _modules._common import safe_send

DATA_URL   = "https://raw.githubusercontent.com/ThanhAli-Official/tarot/main/data.json"
_TIMEOUT   = 15.0
_CACHE: list[dict] | None = None
_CACHE_TS:  float = 0.0
_CACHE_TTL: float = 3600.0

def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    local_path = os.path.join(os.getcwd(), "assets", "fonts", "Roboto-Bold.ttf" if bold else "Roboto-Regular.ttf")
    paths = [
        local_path,
        "C:\\Windows\\Fonts\\arialbd.ttf"    if bold else "C:\\Windows\\Fonts\\arial.ttf",
        "C:\\Windows\\Fonts\\segoeuib.ttf"   if bold else "C:\\Windows\\Fonts\\segoeui.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"     if bold
            else "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
            else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "arial.ttf",
        "DejaVuSans.ttf",
    ]
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()

def _tw(draw: ImageDraw.ImageDraw, text: str, font: Any) -> int:
    try:
        return int(draw.textlength(text, font=font))
    except Exception:
        try:
            return font.getsize(text)[0]
        except Exception:
            return len(text) * 8

def _wrap(draw: ImageDraw.ImageDraw, text: str, font: Any, max_w: int) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        if _tw(draw, cand, font) <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines

def _fetch_deck() -> list[dict[str, Any]]:
    global _CACHE, _CACHE_TS
    now = time.time()
    if _CACHE is not None and (now - _CACHE_TS) < _CACHE_TTL:
        return _CACHE
    resp = requests.get(DATA_URL, timeout=_TIMEOUT,
                        headers={"User-Agent": "Mozilla/5.0"})
    resp.raise_for_status()
    deck = resp.json()
    if not isinstance(deck, list) or not deck:
        raise ValueError("Du lieu tarot khong hop le.")
    _CACHE, _CACHE_TS = deck, now
    return deck

def _parse_index(arg: str, size: int) -> int:
    s = (arg or "").strip()
    if not s or s.lower() == "random":
        return random.randrange(size)
    try:
        n = int(s)
    except ValueError:
        raise ValueError(f"Vui long nhap so tu 1 den {size}.")
    if not 1 <= n <= size:
        raise ValueError(f"So bai phai tu 1 den {size}.")
    return n - 1

def _download_bytes(url: str) -> bytes | None:
    try:
        r = requests.get(url, timeout=_TIMEOUT,
                         headers={"User-Agent": "Mozilla/5.0"}, stream=True)
        r.raise_for_status()
        buf = b""
        for chunk in r.iter_content(8192):
            if chunk:
                buf += chunk
        return buf
    except Exception:
        return None

def _render_tarot_card(card: dict, index: int, total: int,
                       card_bytes: bytes | None) -> str:
    W, H    = 1080, 560
    IMG_W   = 290
    PAD     = 20

    BG_TOP  = (13, 11, 26)
    BG_BOT  = (21, 15, 42)
    PURPLE  = (139, 92, 246)
    GOLD    = (255, 196, 60)
    WHITE   = (232, 236, 255)
    GREY    = (148, 152, 178)
    PINK    = (248, 84, 140)
    TEAL    = (52, 211, 195)
    DARK    = (18, 14, 36)
    SEP_CLR = (50, 42, 82)

    img  = Image.new("RGB", (W, H), BG_TOP)
    draw = ImageDraw.Draw(img)

    for y in range(H):
        t = y / H
        draw.line([(0, y), (W, y)], fill=(
            int(BG_TOP[0] + (BG_BOT[0] - BG_TOP[0]) * t),
            int(BG_TOP[1] + (BG_BOT[1] - BG_TOP[1]) * t),
            int(BG_TOP[2] + (BG_BOT[2] - BG_TOP[2]) * t),
        ))

    for x in range(W):
        t = x / W
        draw.line([(x, 0), (x, 4)], fill=(
            int(139 + (248 - 139) * t),
            int(92  + (84  - 92)  * t),
            int(246 + (140 - 246) * t),
        ))

    rng = random.Random(7)
    for _ in range(90):
        sx = rng.randint(0, W - 1)
        sy = rng.randint(5, H - 1)
        sr = rng.randint(1, 2)
        sa = rng.randint(80, 200)
        star_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(star_layer).ellipse(
            [sx - sr, sy - sr, sx + sr, sy + sr],
            fill=(255, 255, 255, sa),
        )
        img = Image.alpha_composite(img.convert("RGBA"), star_layer).convert("RGB")
    draw = ImageDraw.Draw(img)

    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([-60, 40, 340, H + 40], fill=(100, 50, 220, 22))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    draw = ImageDraw.Draw(img)

    CARD_H = H - PAD * 2
    cx0, cy0 = PAD, PAD

    glow2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd2   = ImageDraw.Draw(glow2)
    for gr in range(30, 0, -4):
        ga = max(0, int(30 * (1 - gr / 30)))
        gd2.rounded_rectangle(
            [cx0 - gr, cy0 - gr, cx0 + IMG_W + gr, cy0 + CARD_H + gr],
            radius=16 + gr, fill=(139, 92, 246, ga),
        )
    img = Image.alpha_composite(img.convert("RGBA"), glow2).convert("RGB")
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle(
        [cx0 - 3, cy0 - 3, cx0 + IMG_W + 3, cy0 + CARD_H + 3],
        radius=18, fill=PURPLE,
    )

    draw.rounded_rectangle(
        [cx0, cy0, cx0 + IMG_W, cy0 + CARD_H],
        radius=16, fill=DARK,
    )

    if card_bytes:
        try:
            ci   = Image.open(BytesIO(card_bytes)).convert("RGB")
            ci   = ci.resize((IMG_W, CARD_H), Image.LANCZOS)
            mask = Image.new("L", (IMG_W, CARD_H), 0)
            ImageDraw.Draw(mask).rounded_rectangle(
                [0, 0, IMG_W - 1, CARD_H - 1], radius=16, fill=255)
            img.paste(ci, (cx0, cy0), mask)
            draw = ImageDraw.Draw(img)
        except Exception:
            draw = ImageDraw.Draw(img)
            _placeholder(draw, cx0, cy0, IMG_W, CARD_H, PURPLE, GOLD)
    else:
        _placeholder(draw, cx0, cy0, IMG_W, CARD_H, PURPLE, GOLD)

    tx   = cx0 + IMG_W + PAD + 18
    ty   = PAD + 8
    maxw = W - tx - PAD - 4

    vi     = card.get("vi") or {}
    name   = (card.get("name")  or "Unknown")[:52]
    suite  = (card.get("suite") or "Unknown")[:44]
    desc   = (vi.get("description")    or "Khong co mo ta.")[:260]
    interp = (vi.get("interpretation") or "Khong co dien dich.")[:210]
    rev    = (vi.get("reversed")       or "Khong co thong tin.")[:170]

    f_badge  = _font(12, bold=True)
    f_name   = _font(30, bold=True)
    f_suite  = _font(15)
    f_lbl    = _font(12, bold=True)
    f_body   = _font(12)
    f_footer = _font(11)

    badge_txt = f"#{index} / {total}"
    bw_b      = _tw(draw, badge_txt, f_badge)
    draw.rounded_rectangle(
        [tx, ty, tx + bw_b + 16, ty + 22],
        radius=8, fill=(50, 32, 100),
    )
    draw.text((tx + 8, ty + 4), badge_txt, fill=PURPLE, font=f_badge)
    ty += 32

    draw.text((tx, ty), name, fill=GOLD, font=f_name)
    ty += 40

    draw.text((tx, ty), suite, fill=PURPLE, font=f_suite)
    ty += 28

    sep_mid = tx + maxw // 2
    draw.line([(tx, ty + 5), (sep_mid - 8, ty + 5)], fill=SEP_CLR, width=1)
    draw.line([(sep_mid + 8, ty + 5), (tx + maxw, ty + 5)], fill=SEP_CLR, width=1)

    diamond_pts = [
        (sep_mid, ty),
        (sep_mid + 6, ty + 5),
        (sep_mid, ty + 10),
        (sep_mid - 6, ty + 5),
        (sep_mid, ty),
    ]
    draw.line(diamond_pts, fill=PURPLE, width=1)
    ty += 20

    def section(label: str, text: str, lbl_clr: tuple, body_clr: tuple,
                 max_lines: int = 3) -> None:
        nonlocal ty
        lw_ = _tw(draw, label, f_lbl)
        draw.rounded_rectangle(
            [tx - 2, ty - 2, tx + lw_ + 10, ty + 17],
            radius=5, fill=(38, 28, 68),
        )
        draw.text((tx + 4, ty), label, fill=lbl_clr, font=f_lbl)
        ty += 22
        for line in _wrap(draw, text, f_body, maxw)[:max_lines]:
            draw.text((tx + 6, ty), line, fill=body_clr, font=f_body)
            ty += 17
        ty += 6

    section("Mo ta:",     desc,   GOLD,  WHITE,                3)
    section("Dien dich:", interp, TEAL,  (205, 222, 240),      3)
    section("Nguoc:",     rev,    PINK,  GREY,                  2)

    ft  = f"Tarot Bot  |  Card {index}/{total}  |  Use /tarot <number>"
    fw  = _tw(draw, ft, f_footer)
    draw.text(((W - fw) // 2, H - 18), ft, fill=(70, 64, 102), font=f_footer)

    out_dir  = os.path.join(os.getcwd(), "temp", "tarot")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"card_{index}.png")
    img.save(out_path, "PNG")
    return out_path

def _placeholder(draw: ImageDraw.ImageDraw,
                 x: int, y: int, w: int, h: int,
                 border_clr: tuple, text_clr: tuple) -> None:
    cx, cy = x + w // 2, y + h // 2

    margin = 16
    draw.rounded_rectangle(
        [x + margin, y + margin, x + w - margin, y + h - margin],
        radius=10, outline=border_clr, width=1,
    )

    f   = _font(22, bold=True)
    tw_ = _tw(draw, "TAROT", f)
    draw.text((cx - tw_ // 2, cy - 36), "TAROT", fill=text_clr, font=f)

    d_pts = [
        (cx,      cy + 4),
        (cx + 18, cy + 22),
        (cx,      cy + 40),
        (cx - 18, cy + 22),
        (cx,      cy + 4),
    ]
    draw.line(d_pts, fill=border_clr, width=1)

    draw.line([(cx - 18, cy + 22), (cx + 18, cy + 22)], fill=border_clr, width=1)
    draw.line([(cx, cy + 4), (cx, cy + 40)], fill=border_clr, width=1)

    for dx_, dy_ in [(x + margin + 8, y + margin + 8),
                     (x + w - margin - 8, y + margin + 8),
                     (x + margin + 8, y + h - margin - 8),
                     (x + w - margin - 8, y + h - margin - 8)]:
        sz = 8
        draw.line([(dx_ - sz, dy_), (dx_ + sz, dy_)], fill=border_clr, width=1)
        draw.line([(dx_, dy_ - sz), (dx_, dy_ + sz)], fill=border_clr, width=1)

def cmd_tarot(bot: Any, snap: Any, arg: str) -> None:
    from _core._utils import log

    try:
        deck = _fetch_deck()
    except Exception as exc:
        safe_send(bot, snap, f"Khong the tai du lieu tarot: {exc}")
        return

    try:
        idx = _parse_index(arg, len(deck))
    except ValueError as exc:
        safe_send(bot, snap, str(exc))
        return

    card     = deck[idx]
    card_num = idx + 1
    total    = len(deck)

    image_url  = str(card.get("image") or "").strip()
    card_bytes: bytes | None = None
    if image_url:
        log("bot", f"[tarot] Dang tai anh la #{card_num}")
        card_bytes = _download_bytes(image_url)

    img_path: str | None = None
    try:
        img_path = _render_tarot_card(card, card_num, total, card_bytes)
    except Exception as exc:
        log("warn", f"[tarot] Render loi: {exc}")

    vi     = card.get("vi") or {}
    name   = card.get("name")  or "Unknown"
    suite  = card.get("suite") or "Unknown"
    desc   = (vi.get("description")   or "")[:120]
    interp = (vi.get("interpretation") or "")[:100]
    caption = (
        f"[ BOI BAI TAROT ]\n"
        f"{'─' * 22}\n"
        f"La bai : {name}  ({card_num}/{total})\n"
        f"Bo     : {suite}\n"
        f"{'─' * 22}\n"
        f"Mo ta  : {desc}\n"
        f"Y nghia: {interp}"
    )

    if img_path and os.path.exists(img_path):
        try:
            from _messaging._attachments import func as upload_attachment
            up  = upload_attachment(img_path, bot.dataFB)
            aid = up and up.get("attachmentID")
            if aid:
                bot._reply(snap, caption, typeAttachment="image", attachmentID=aid)
                return
        except Exception as exc:
            log("warn", f"[tarot] Upload loi: {exc}")
        finally:
            try:
                if os.path.exists(img_path):
                    os.remove(img_path)
            except Exception:
                pass

    safe_send(bot, snap, caption)

COMMANDS  = {"tarot": cmd_tarot}

HELP_INFO = {
    "tarot": {
        "desc":    "Rut bai Tarot ngau nhien hoac theo so — hien thi anh card dep.",
        "usage":   "{p}tarot [so]",
        "example": "{p}tarot\n   {p}tarot 5",
    }
}