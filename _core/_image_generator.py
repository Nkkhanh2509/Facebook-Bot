from __future__ import annotations
import os
import logging
import threading
import urllib.request
from PIL import Image, ImageDraw, ImageFont

log = logging.getLogger(__name__)

_FONT_SOURCES: dict[str, list[str]] = {
    "Roboto-Regular.ttf": [

        "https://raw.githubusercontent.com/googlefonts/roboto/main/fonts/ttf/Roboto-Regular.ttf",

        "https://fonts.bunny.net/roboto/files/roboto-latin-400-normal.ttf",

        "https://raw.githubusercontent.com/TypeNetwork/Roboto/main/fonts/ttf/Roboto-Regular.ttf",
    ],
    "Roboto-Bold.ttf": [
        "https://raw.githubusercontent.com/googlefonts/roboto/main/fonts/ttf/Roboto-Bold.ttf",
        "https://fonts.bunny.net/roboto/files/roboto-latin-700-normal.ttf",
        "https://raw.githubusercontent.com/TypeNetwork/Roboto/main/fonts/ttf/Roboto-Bold.ttf",
    ],
}

_font_lock   = threading.Lock()
_fonts_ready = False

def _ensure_fonts() -> None:
    def _worker():
        global _fonts_ready
        with _font_lock:
            if _fonts_ready:
                return
            font_dir = os.path.join(os.getcwd(), "assets", "fonts")
            os.makedirs(font_dir, exist_ok=True)
            for filename, urls in _FONT_SOURCES.items():
                dest = os.path.join(font_dir, filename)
                if os.path.exists(dest):
                    continue
                _download_font(urls, dest, filename)
            _fonts_ready = True
    t = threading.Thread(target=_worker, daemon=True)
    t.start()

def _download_font(urls: list[str], dest: str, filename: str, retries: int = 3) -> None:
    headers = {"User-Agent": "Mozilla/5.0 (compatible; MinatoBot/1.0)"}
    for url in urls:
        for attempt in range(1, retries + 1):
            try:
                log.info("[Font] Dang tai %s tu %s (lan %d)...",
                         filename, url.split("/")[-1], attempt)
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=20) as resp, \
                     open(dest, "wb") as f:
                    data = resp.read()
                    if len(data) < 10_000:
                        raise ValueError(f"File qua nho ({len(data)} bytes), co the la loi")
                    f.write(data)
                log.info("[Font] Tai thanh cong: %s (%d KB)",
                         filename, len(data) // 1024)
                return
            except Exception as exc:
                log.warning("[Font] URL=%s lan=%d that bai: %s", url, attempt, exc)
                if os.path.exists(dest):
                    try:
                        os.remove(dest)
                    except OSError:
                        pass
    log.error("[Font] KHONG the tai %s tu tat ca URL. Se dung font mac dinh.", filename)

def get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    _ensure_fonts()

    fname      = "Roboto-Bold.ttf"  if bold else "Roboto-Regular.ttf"
    local_path = os.path.join(os.getcwd(), "assets", "fonts", fname)

    paths = [
        local_path,

        "C:\\Windows\\Fonts\\segoeuib.ttf" if bold else "C:\\Windows\\Fonts\\segoeuil.ttf",
        "C:\\Windows\\Fonts\\segoeuib.ttf" if bold else "C:\\Windows\\Fonts\\segoeui.ttf",
        "C:\\Windows\\Fonts\\calibrib.ttf" if bold else "C:\\Windows\\Fonts\\calibri.ttf",
        "C:\\Windows\\Fonts\\arialbd.ttf"  if bold else "C:\\Windows\\Fonts\\arial.ttf",

        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"     if bold
            else "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
            else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()

def _tw(draw: ImageDraw.ImageDraw, text: str, font) -> int:
    try:
        return int(draw.textlength(text, font=font))
    except Exception:
        try:
            return font.getsize(text)[0]
        except Exception:
            return len(text) * 8

def wrap_text(draw, text: str, font, max_width: int) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    cur = words[0]
    for word in words[1:]:
        cand = f"{cur} {word}"
        if _tw(draw, cand, font) <= max_width:
            cur = cand
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines

def _gradient_bg(img: Image.Image, top: tuple, bot: tuple) -> None:
    draw = ImageDraw.Draw(img)
    W, H = img.size
    for y in range(H):
        t = y / max(H - 1, 1)
        draw.line([(0, y), (W, y)], fill=(
            int(top[0] + (bot[0] - top[0]) * t),
            int(top[1] + (bot[1] - top[1]) * t),
            int(top[2] + (bot[2] - top[2]) * t),
        ))

def _temp_path(name: str) -> str:
    d = os.path.join(os.getcwd(), "temp")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, name)

def generate_stats_card(uptime_str, uid, prefix, cmd_count,
                        os_info, py_version, mem_mb="N/A") -> str:
    W, H = 1000, 520

    C_BG     = (6,  10, 24)
    C_BG2    = (12, 18, 44)
    C_PANEL  = (16, 22, 46)
    C_CARD   = (20, 28, 56)
    C_WHITE  = (232, 240, 255)
    C_GREY   = (148, 162, 200)
    C_BLUE   = (66,  134, 255)
    C_CYAN   = (50,  210, 205)
    C_YELL   = (255, 196, 58)
    C_PINK   = (240, 88,  136)
    C_GREEN  = (72,  214, 140)
    C_PURP   = (162, 104, 255)
    C_GRID   = (26,  32,  64)
    C_SEP    = (38,  50,  90)
    C_MUTED  = (66,  80,  120)

    img = Image.new("RGB", (W, H), C_BG)
    _gradient_bg(img, C_BG, C_BG2)
    draw = ImageDraw.Draw(img)

    for gy in range(0, H, 60):
        draw.line([(0, gy), (W, gy)], fill=C_GRID, width=1)

    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd   = ImageDraw.Draw(glow)
    gd.ellipse([-180, -120, 500, 520], fill=(60, 120, 255, 15))
    gd.ellipse([540,   60, 1180, 740], fill=(200, 80, 255,  10))
    gd.ellipse([160,  280,  820, 860], fill=(46, 230, 210,   8))
    img  = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    draw = ImageDraw.Draw(img)

    for x in range(W):
        t = x / W
        r = int(C_BLUE[0]  + (C_PURP[0] - C_BLUE[0])  * t)
        g = int(C_BLUE[1]  + (C_PURP[1] - C_BLUE[1])  * t)
        b = int(C_BLUE[2]  + (C_PURP[2] - C_BLUE[2])  * t)
        draw.line([(x, 0), (x, 4)], fill=(r, g, b))

    f_title  = get_font(34, bold=True)
    f_sub    = get_font(14)
    f_lbl    = get_font(12, bold=True)
    f_val    = get_font(20, bold=True)
    f_badge  = get_font(14, bold=True)
    f_footer = get_font(12)

    draw.text((32, 16), "SYSTEM  INFO", fill=C_WHITE,  font=f_title)
    draw.text((32, 64), "Bot status  /  uptime  /  performance",
              fill=C_GREY, font=f_sub)

    draw.line([(28, 96), (W - 28, 96)], fill=C_SEP, width=1)

    draw.rounded_rectangle([20, 106, W - 20, H - 56],
                            radius=20, fill=C_PANEL, outline=C_GRID, width=1)

    STATS = [
        ("UID BOT",  str(uid)[:26],         C_BLUE),
        ("PREFIX",   f"'{prefix}'",          C_YELL),
        ("UPTIME",   uptime_str,             C_GREEN),
        ("OS",       (os_info or "")[:24],   C_PINK),
        ("PYTHON",   py_version,             C_CYAN),
        ("RAM",      str(mem_mb),            C_PURP),
    ]
    COLS  = 3
    CW    = 282
    CH    = 118
    GAP_X = 16
    GAP_Y = 16
    SX    = 34
    SY    = 120

    for i, (lbl, val, accent) in enumerate(STATS):
        col = i % COLS
        row = i // COLS
        cx  = SX + col * (CW + GAP_X)
        cy  = SY + row * (CH + GAP_Y)

        draw.rounded_rectangle([cx, cy, cx + CW, cy + CH],
                                radius=14, fill=C_CARD)

        draw.rounded_rectangle([cx + 2, cy + 2, cx + CW - 2, cy + 28],
                                radius=12, fill=(
                                    min(255, C_CARD[0] + 8),
                                    min(255, C_CARD[1] + 10),
                                    min(255, C_CARD[2] + 14),
                                ))

        draw.rounded_rectangle([cx, cy, cx + CW, cy + 5],
                                radius=4, fill=accent)

        draw.text((cx + 14, cy + 14), lbl, fill=accent, font=f_lbl)

        val_lines = wrap_text(draw, val, f_val, CW - 28)
        for li, line in enumerate(val_lines[:2]):
            draw.text((cx + 14, cy + 44 + li * 26), line,
                      fill=C_WHITE, font=f_val)

        draw.line([(cx + 14, cy + CH - 12), (cx + CW - 14, cy + CH - 12)],
                  fill=C_SEP, width=1)

    badge_txt = f"{cmd_count}  commands  loaded"
    bw_       = _tw(draw, badge_txt, f_badge)
    bx_center = (W - bw_) // 2
    by_       = H - 50

    draw.rounded_rectangle(
        [bx_center - 20, by_ - 4, bx_center + bw_ + 20, by_ + 28],
        radius=14, fill=C_BLUE,
    )

    draw.rounded_rectangle(
        [bx_center - 20, by_ - 4, bx_center + bw_ + 20, by_ + 1],
        radius=4, fill=(120, 180, 255),
    )
    draw.text((bx_center, by_), badge_txt, fill=C_WHITE, font=f_badge)

    ft  = "Powered by Minato Bot"
    fw_ = _tw(draw, ft, f_footer)
    draw.text((W - fw_ - 28, H - 30), ft, fill=C_MUTED, font=f_footer)

    img.save(_temp_path("stats.png"), "PNG")
    return _temp_path("stats.png")

def generate_menu_card(cmds, prefix, descriptions=None,
                       page_number=None, total_pages=None) -> str:
    descriptions = descriptions or {}
    COLS  = 2 if len(cmds) <= 6 else 3
    rows  = (len(cmds) + COLS - 1) // COLS
    W     = 1080
    H     = max(200 + rows * 110 + 60, 580)

    C_BG    = (7,  6, 20)
    C_BG2   = (14, 10, 36)
    C_PURP  = (140, 82, 255)
    C_PURP2 = (180, 120, 255)
    C_GOLD  = (255, 200, 70)
    C_CARD  = (22, 18, 50)
    C_WHITE = (235, 238, 255)
    C_GREY  = (140, 148, 185)
    C_MUTED = (70, 76, 115)
    C_CYAN  = (56, 220, 210)
    C_PINK  = (240, 90, 150)
    ACCENTS = [C_PURP, C_CYAN, C_GOLD, C_PINK,
               (100, 200, 120), (255, 150, 60),
               (80, 160, 255), (200, 100, 255)]

    img = Image.new("RGB", (W, H), C_BG)
    draw_bg = ImageDraw.Draw(img)
    for y in range(H):
        t = y / max(H - 1, 1)
        draw_bg.line([(0, y), (W, y)], fill=(
            int(C_BG[0] + (C_BG2[0] - C_BG[0]) * t),
            int(C_BG[1] + (C_BG2[1] - C_BG[1]) * t),
            int(C_BG[2] + (C_BG2[2] - C_BG[2]) * t),
        ))

    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd   = ImageDraw.Draw(glow)
    gd.ellipse([-200, -150, 500, 500], fill=(120, 60, 255, 18))
    gd.ellipse([600,  -80, 1300, 620], fill=(56, 220, 210, 12))
    gd.ellipse([200,  H - 200, 900, H + 300], fill=(240, 90, 150, 10))
    img  = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    draw = ImageDraw.Draw(img)

    for x in range(W):
        t = x / W
        draw.line([(x, 0), (x, 5)], fill=(
            int(C_PURP[0] + (C_CYAN[0] - C_PURP[0]) * t),
            int(C_PURP[1] + (C_CYAN[1] - C_PURP[1]) * t),
            int(C_PURP[2] + (C_CYAN[2] - C_PURP[2]) * t),
        ))

    draw.rectangle([0, 6, W, 110], fill=(15, 12, 38))
    draw.line([(0, 110), (W, 110)], fill=(40, 35, 80), width=1)

    f_title = get_font(32, bold=True)
    f_sub   = get_font(14)
    f_badge = get_font(13, bold=True)
    f_cmd   = get_font(15, bold=True)
    f_desc  = get_font(12)
    f_foot  = get_font(11)

    title = "MENU LENH BOT"
    if page_number and total_pages:
        title = f"MENU LENH BOT  [{page_number}/{total_pages}]"
    draw.text((28, 18), title, fill=C_GOLD, font=f_title)
    draw.ellipse([28, 68, 35, 75], fill=C_PURP)
    draw.text((42, 62),
              f"Prefix: '{prefix}'    |    {len(cmds)} commands available",
              fill=C_GREY, font=f_sub)

    badge = f"{len(cmds)} cmds"
    bw    = _tw(draw, badge, f_badge)
    bx0   = W - bw - 50
    draw.rounded_rectangle([bx0 - 14, 30, W - 28, 76],
                            radius=14, fill=C_PURP, outline=C_PURP2, width=1)
    draw.text((bx0 - 6, 38), badge, fill=C_WHITE, font=f_badge)

    draw.rounded_rectangle([14, 120, W - 14, H - 44],
                            radius=18, fill=(18, 14, 42),
                            outline=(45, 38, 90), width=1)

    CW  = (W - 14*2 - 20 - (COLS - 1) * 14) // COLS
    CH  = 98
    PX  = 20
    PY  = 130

    for i, cmd in enumerate(cmds):
        col    = i % COLS
        row    = i // COLS
        cx     = PX + col * (CW + 14)
        cy     = PY + row * (CH + 10)
        accent = ACCENTS[i % len(ACCENTS)]

        draw.rounded_rectangle([cx, cy, cx + CW, cy + CH],
                                radius=12, fill=C_CARD)
        draw.rounded_rectangle([cx + 1, cy + 1, cx + CW - 1, cy + 20],
                                radius=10, fill=(30, 25, 62))
        draw.rounded_rectangle([cx, cy + 10, cx + 4, cy + CH - 10],
                                radius=2, fill=accent)

        ic = 18
        draw.ellipse([cx + 14, cy + 12, cx + 14 + ic, cy + 12 + ic],
                     fill=accent)
        f_ic  = get_font(10, bold=True)
        init  = cmd[0].upper()
        iw    = _tw(draw, init, f_ic)
        draw.text((cx + 14 + (ic - iw) // 2, cy + 14),
                  init, fill=C_WHITE, font=f_ic)

        draw.text((cx + 42, cy + 12), f"{prefix}{cmd}",
                  fill=C_GOLD, font=f_cmd)

        desc = descriptions.get(cmd, f"Use {prefix}help {cmd}")
        for li, line in enumerate(wrap_text(draw, desc, f_desc, CW - 52)[:2]):
            draw.text((cx + 42, cy + 44 + li * 18), line,
                      fill=C_GREY, font=f_desc)

        draw.line([(cx + 14, cy + CH - 8), (cx + CW - 14, cy + CH - 8)],
                  fill=(40, 36, 78), width=1)

    foot = f"{prefix}help <lenh>  for details"
    if page_number and total_pages:
        foot = f"Trang {page_number}/{total_pages}   *   {foot}"
    fw = _tw(draw, foot, f_foot)
    draw.text(((W - fw) // 2, H - 30), foot, fill=C_MUTED, font=f_foot)
    for dx in [-16, -8, 0, 8, 16]:
        draw.ellipse([(W // 2) + dx - 2, H - 10,
                      (W // 2) + dx + 2, H - 6], fill=(70, 60, 110))

    name = "menu.png" if page_number is None else f"menu_{page_number}.png"
    img.save(_temp_path(name), "PNG")
    return _temp_path(name)

def generate_menu_cards(cmds, prefix, descriptions=None, max_per_page: int = 12) -> list[str]:
    descriptions = descriptions or {}
    if not cmds:
        return []
    pages = [cmds[i: i + max_per_page] for i in range(0, len(cmds), max_per_page)]
    paths = []
    for pn, page in enumerate(pages, 1):
        pdesc = {c: descriptions.get(c, f"Use {prefix}help {c}") for c in page}
        paths.append(generate_menu_card(page, prefix, pdesc, pn, len(pages)))
    return paths

def generate_menu_image(entries: list, prefix: str = "/") -> str:
    if not entries:
        return ""

    cmds  = [e[0] for e in entries]
    descs = {e[0]: e[2] for e in entries}
    return generate_menu_card(cmds, prefix, descs, page_number=None, total_pages=None)

def _safe_textlen(draw, text: str, font) -> int:
    return _tw(draw, text, font)