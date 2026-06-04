
from __future__ import annotations

import os
import re
import time
import random
from io import BytesIO
from typing import Any

import requests
from PIL import Image, ImageDraw, ImageFont

from _modules._common import safe_send

_BASE       = "https://www.tikwm.com"
_UA         = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
_HDR_API    = {"User-Agent": _UA, "Accept": "application/json", "Referer": _BASE}
_HDR_DL     = {"User-Agent": _UA, "Referer": _BASE}
_T_API      = 20
_T_DL       = 90
_T_IMG      = 15

_TT_URL_RE = re.compile(
    r"https?://(?:www\.|vm\.|vt\.)?tiktok\.com/\S+",
    re.IGNORECASE,
)

def _api(path: str, params: dict, retries: int = 2) -> dict:
    url = f"{_BASE}{path}"
    for attempt in range(retries + 1):
        try:
            r = requests.get(url, params=params, headers=_HDR_API, timeout=_T_API)
            r.raise_for_status()
            return r.json()
        except Exception as exc:
            if attempt == retries:
                raise
            time.sleep(0.8 + random.random() * 0.8)
    return {}

def _download_file(url: str, dest: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
    r = requests.get(url, headers=_HDR_DL, stream=True, timeout=_T_DL)
    r.raise_for_status()
    with open(dest, "wb") as f:
        for chunk in r.iter_content(8192):
            if chunk:
                f.write(chunk)

def _fetch_image(url: str) -> Image.Image | None:
    if not url:
        return None
    try:
        r = requests.get(url, headers={"User-Agent": _UA}, timeout=_T_IMG)
        r.raise_for_status()
        img = Image.open(BytesIO(r.content))
        return img.convert("RGBA")
    except Exception:
        return None

def _cleanup(path: str | None) -> None:
    try:
        if path and os.path.exists(path):
            os.remove(path)
    except Exception:
        pass

def _fmt_num(n: Any) -> str:
    try:
        n = int(n)
    except Exception:
        return str(n) if n else "0"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)

def _normalize_user(user: dict, stats: dict | None = None) -> dict:
    s = stats or {}
    return {

        "id":         user.get("id") or "",
        "unique_id":  user.get("uniqueId") or user.get("unique_id") or "",
        "nickname":   user.get("nickname") or "",
        "signature":  user.get("signature") or "",
        "verified":   user.get("verified") or False,

        "avatar": (
            user.get("avatarMedium") or
            user.get("avatarLarger") or
            user.get("avatarThumb") or
            user.get("avatar") or ""
        ),

        "follower_count":  int(s.get("followerCount")  or user.get("follower_count")  or 0),
        "following_count": int(s.get("followingCount") or user.get("following_count") or 0),
        "heart_count":     int(s.get("heartCount")     or s.get("heart") or
                               user.get("heart_count") or user.get("hearts") or 0),
        "video_count":     int(s.get("videoCount")     or user.get("video_count")     or 0),
    }

def _upload_and_reply(bot: Any, snap: Any, file_path: str,
                      caption: str, media_type: str) -> bool:
    try:
        from _messaging._attachments import func as upload_attachment
        up  = upload_attachment(file_path, bot.dataFB)
        aid = up and up.get("attachmentID")
        if aid:
            bot._reply(snap, caption, typeAttachment=media_type, attachmentID=aid)
            return True
    except Exception:
        pass
    return False

def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    local_path = os.path.join(os.getcwd(), "assets", "fonts", "Roboto-Bold.ttf" if bold else "Roboto-Regular.ttf")
    paths = [
        local_path,
        "C:\\Windows\\Fonts\\arialbd.ttf"    if bold else "C:\\Windows\\Fonts\\arial.ttf",
        "C:\\Windows\\Fonts\\segoeuib.ttf"   if bold else "C:\\Windows\\Fonts\\segoeui.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"    if bold
            else "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
            else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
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

def _render_user_card(user: dict) -> str:
    W, H        = 1000, 520
    BG          = (10, 10, 18)
    PANEL_BG    = (15, 15, 30)
    ACCENT      = (255, 45, 85)
    SEP         = (40, 36, 60)
    WHITE       = (240, 242, 255)
    MUTED       = (140, 140, 170)
    HANDLE_CLR  = (180, 175, 210)
    BLUE_BADGE  = (29, 115, 230)
    PANEL_W     = 320

    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        r = int(10 + t * 10)
        g = int(10 + t * 6)
        b = int(18 + t * 16)
        draw.line([(0, y), (W, y)], fill=(r, g, b))

    draw.rectangle([0, 0, PANEL_W, H], fill=PANEL_BG)

    rng = random.Random(42)
    for gy in range(12, H - 8, 22):
        for gx in range(12, PANEL_W - 8, 22):
            alpha_val = rng.randint(12, 28)
            dot_r = int(PANEL_BG[0] + alpha_val)
            dot_g = int(PANEL_BG[1] + alpha_val)
            dot_b = int(PANEL_BG[2] + alpha_val)
            draw.rectangle([gx, gy, gx + 1, gy + 1],
                            fill=(dot_r, dot_g, dot_b))

    draw.rectangle([0, 0, 6, H], fill=ACCENT)

    AV       = 200
    AV_X     = (PANEL_W - AV) // 2
    AV_Y     = (H - AV) // 2 - 14

    glow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)
    cx_g, cy_g = AV_X + AV // 2, AV_Y + AV // 2
    for radius_step in range(90, 0, -6):
        alpha_step = max(0, int(38 * (1 - radius_step / 90)))
        gd.ellipse(
            [cx_g - radius_step, cy_g - radius_step,
             cx_g + radius_step, cy_g + radius_step],
            fill=(255, 45, 85, alpha_step),
        )
    img = Image.alpha_composite(img.convert("RGBA"), glow_layer).convert("RGB")
    draw = ImageDraw.Draw(img)

    ring_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ring_d = ImageDraw.Draw(ring_layer)
    ring_d.ellipse(
        [AV_X - 5, AV_Y - 5, AV_X + AV + 4, AV_Y + AV + 4],
        outline=(255, 45, 85, 230), width=3,
    )
    img = Image.alpha_composite(img.convert("RGBA"), ring_layer).convert("RGB")
    draw = ImageDraw.Draw(img)

    avatar_url = (user.get("avatar") or "").strip()
    av_img = _fetch_image(avatar_url) if avatar_url else None

    mask = Image.new("L", (AV, AV), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, AV - 1, AV - 1), fill=255)

    if av_img:
        av_img = av_img.resize((AV, AV), Image.LANCZOS).convert("RGB")
        img.paste(av_img, (AV_X, AV_Y), mask)
    else:
        ph = Image.new("RGB", (AV, AV), (36, 30, 55))
        ph_d = ImageDraw.Draw(ph)
        ltr = (user.get("nickname") or "T")[:1].upper()
        pf = _font(52, bold=True)
        tmp_draw = ImageDraw.Draw(Image.new("RGB", (1, 1)))
        lw = _tw(tmp_draw, ltr, pf)
        ph_d.text(((AV - lw) // 2, AV // 2 - 32), ltr,
                  fill=(255, 45, 85), font=pf)
        img.paste(ph, (AV_X, AV_Y), mask)

    draw = ImageDraw.Draw(img)

    tt_lbl  = "TikTok"
    tt_f    = _font(11, bold=True)
    tt_w    = _tw(draw, tt_lbl, tt_f)
    draw.rounded_rectangle(
        [AV_X + (AV - tt_w) // 2 - 8, AV_Y + AV + 10,
         AV_X + (AV - tt_w) // 2 + tt_w + 8, AV_Y + AV + 30],
        radius=8, fill=ACCENT,
    )
    draw.text((AV_X + (AV - tt_w) // 2, AV_Y + AV + 13),
              tt_lbl, fill=(255, 255, 255), font=tt_f)

    TX   = PANEL_W + 30
    TY   = 32
    MAXW = W - TX - 28

    nickname  = (user.get("nickname")  or "N/A")[:36]
    unique_id = (user.get("unique_id") or "N/A")[:28]
    signature = (user.get("signature") or "")[:140]
    verified  = user.get("verified") or False

    f_name  = _font(34, bold=True)
    f_uid   = _font(16)
    f_bio   = _font(13)
    f_stat  = _font(28, bold=True)
    f_slbl  = _font(11)
    f_ver   = _font(11, bold=True)

    draw.text((TX, TY), nickname, fill=(240, 242, 255), font=f_name)
    nw = _tw(draw, nickname, f_name)
    if verified:
        vx, vy = TX + nw + 12, TY + 8
        vtext  = " Verified "
        vtw    = _tw(draw, vtext, f_ver)
        draw.rounded_rectangle([vx, vy, vx + vtw + 4, vy + 22],
                                radius=6, fill=(29, 115, 230))
        draw.text((vx + 2, vy + 3), vtext, fill=(255, 255, 255), font=f_ver)

    draw.text((TX, TY + 46), f"@{unique_id}", fill=(180, 175, 215), font=f_uid)

    bio_bottom = TY + 84
    if signature:
        bio_lines = _wrap(draw, signature, f_bio, MAXW)
        for i, line in enumerate(bio_lines[:2]):
            draw.text((TX, bio_bottom + i * 20), line,
                      fill=(145, 145, 175), font=f_bio)
        bio_bottom += min(len(bio_lines), 2) * 20 + 4

    sep_y = TY + 148
    draw.line([(TX, sep_y), (W - 22, sep_y)], fill=(40, 36, 60), width=1)

    stats_data = [
        ("FOLLOWERS", _fmt_num(user.get("follower_count")  or 0), (66, 140, 255)),
        ("FOLLOWING",  _fmt_num(user.get("following_count") or 0), (72, 215, 140)),
        ("LIKES",      _fmt_num(user.get("heart_count")     or 0), (255, 70, 110)),
        ("VIDEOS",     _fmt_num(user.get("video_count")     or 0), (165, 105, 255)),
    ]
    avail_w = W - TX - 26
    col_w   = avail_w // 4
    stats_y = sep_y + 14

    for i, (lbl, val, accent_c) in enumerate(stats_data):
        sx = TX + i * col_w

        draw.rounded_rectangle(
            [sx, stats_y, sx + col_w - 8, stats_y + 74],
            radius=10, fill=(18, 16, 36),
        )

        draw.rounded_rectangle(
            [sx, stats_y, sx + col_w - 8, stats_y + 4],
            radius=4, fill=accent_c,
        )

        draw.text((sx + 10, stats_y + 12), val,
                  fill=(240, 242, 255), font=f_stat)

        draw.text((sx + 10, stats_y + 50), lbl,
                  fill=(130, 130, 160), font=f_slbl)

    out_dir  = os.path.join(os.getcwd(), "temp", "tikwm")
    os.makedirs(out_dir, exist_ok=True)
    safe_uid = re.sub(r"[^A-Za-z0-9_.-]", "_",
                      str(user.get("unique_id") or "user"))
    out_path = os.path.join(out_dir, f"tt_user_{safe_uid}.png")
    img.save(out_path, "PNG")
    return out_path

def _fmt_user_text(user: dict) -> str:
    return (
        f"🔎 TikTok  @{user.get('unique_id') or 'N/A'}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📛 Tên     : {user.get('nickname') or 'N/A'}\n"
        f"🆔 ID      : {user.get('id') or 'N/A'}\n"
        f"📝 Bio     : {(user.get('signature') or 'Không có')[:100]}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 Followers : {_fmt_num(user.get('follower_count') or 0)}\n"
        f"➡️  Following  : {_fmt_num(user.get('following_count') or 0)}\n"
        f"❤️  Likes      : {_fmt_num(user.get('heart_count') or 0)}\n"
        f"🎬 Videos     : {_fmt_num(user.get('video_count') or 0)}"
    )

def _fmt_video_list(header: str, videos: list[dict], show_n: int = 6) -> str:
    lines = [header, "━━━━━━━━━━━━━━━━━━━━━━"]
    for i, v in enumerate(videos[:show_n], 1):
        title  = (v.get("title") or "(No title)")[:70]
        dur    = v.get("duration") or 0
        likes  = _fmt_num(v.get("digg_count") or 0)
        plays  = _fmt_num(v.get("play_count")  or 0)
        link   = v.get("play") or v.get("wmplay") or "N/A"
        lines.append(f"{i}. {title}")
        lines.append(f"   ⏱ {dur}s  ❤️ {likes}  ▶ {plays}")
        lines.append(f"   🔗 {link}")
    return "\n".join(lines)

def _handle_info(bot: Any, snap: Any, raw: str) -> None:
    username = raw[5:].strip().lstrip("@")
    if not username:
        safe_send(bot, snap, "⚠️ Thiếu username. VD: /tt info @taikhoan")
        return

    data = _api("/api/user/info", {"unique_id": username})
    if data.get("code") != 0:
        msg = data.get("msg") or "Không lấy được thông tin user."
        safe_send(bot, snap, f"❌ {msg}")
        return

    payload = data.get("data") or {}
    user    = payload.get("user")  or {}
    stats   = payload.get("stats") or {}

    if not user:
        safe_send(bot, snap, "❌ Không tìm thấy user này.")
        return

    normalized = _normalize_user(user, stats)

    img_path: str | None = None
    try:
        img_path = _render_user_card(normalized)
        uid_display = normalized.get("unique_id") or username
        caption = (
            f"🔎 @{uid_display}\n"
            f"👥 {_fmt_num(normalized.get('follower_count') or 0)} followers  "
            f"❤️ {_fmt_num(normalized.get('heart_count') or 0)} likes"
        )
        if not _upload_and_reply(bot, snap, img_path, caption, "image"):
            safe_send(bot, snap, _fmt_user_text(normalized))
    except Exception:
        safe_send(bot, snap, _fmt_user_text(normalized))
    finally:
        _cleanup(img_path)

def _handle_posts(bot: Any, snap: Any, raw: str) -> None:

    tail  = raw[6:].strip()
    parts = tail.split(None, 2)
    if not parts:
        safe_send(bot, snap, "⚠️ Thiếu username. VD: /tt posts @taikhoan [10] [0]")
        return

    username = parts[0].lstrip("@")
    count    = parts[1] if len(parts) > 1 else "6"
    cursor   = parts[2] if len(parts) > 2 else "0"

    data = _api("/api/user/posts", {
        "unique_id": username,
        "count":     count,
        "cursor":    cursor,
    })
    if data.get("code") != 0:
        safe_send(bot, snap, f"❌ {data.get('msg') or 'Lỗi lấy danh sách video.'}")
        return

    d      = data.get("data") or {}
    videos = d.get("videos") or []
    if not videos:
        safe_send(bot, snap, f"📭 @{username} chưa có video hoặc tài khoản riêng tư.")
        return

    has_more = "✅" if d.get("hasMore") else "❌"
    next_cur = d.get("cursor") or "?"
    text     = _fmt_video_list(f"🎬 Video của @{username}:", videos)
    text    += f"\n\n📌 cursor tiếp theo: {next_cur}  hasMore: {has_more}"
    safe_send(bot, snap, text)

def _handle_search(bot: Any, snap: Any, raw: str) -> None:
    tail  = raw[7:].strip()
    if not tail:
        safe_send(bot, snap, "⚠️ Thiếu từ khoá. VD: /tt search tên bài hát [10] [0]")
        return

    tokens = tail.split()
    count  = "6"
    cursor = "0"
    if len(tokens) >= 2 and tokens[-1].isdigit() and tokens[-2].isdigit():
        cursor  = tokens[-1]
        count   = tokens[-2]
        keyword = " ".join(tokens[:-2])
    elif len(tokens) >= 1 and tokens[-1].isdigit():
        count   = tokens[-1]
        keyword = " ".join(tokens[:-1])
    else:
        keyword = tail

    if not keyword:
        safe_send(bot, snap, "⚠️ Thiếu từ khoá.")
        return

    data = _api("/api/search/video", {
        "keyword": keyword,
        "count":   count,
        "cursor":  cursor,
    })
    if data.get("code") != 0:
        safe_send(bot, snap, f"❌ {data.get('msg') or 'Không tìm được video.'}")
        return

    d      = data.get("data") or {}
    videos = d.get("videos") or []
    if not videos:
        safe_send(bot, snap, f"🔍 Không có kết quả cho: {keyword}")
        return

    has_more = "✅" if d.get("hasMore") else "❌"
    next_cur = d.get("cursor") or "?"
    text     = _fmt_video_list(f"🔎 Kết quả: {keyword}", videos)
    text    += f"\n\n📌 cursor tiếp theo: {next_cur}  hasMore: {has_more}"
    safe_send(bot, snap, text)

def _handle_video(bot: Any, snap: Any, url: str) -> None:
    data = _api("/api/", {"url": url})
    if data.get("code") != 0:
        safe_send(bot, snap, f"❌ {data.get('msg') or 'Không lấy được video.'}")
        return

    item = data.get("data") or {}

    play_url = item.get("play") or item.get("wmplay")
    if not play_url:
        safe_send(bot, snap, "❌ Không có link video để tải.")
        return

    thread_id = str(snap.get("replyToID") or snap.get("thread_id") or "")
    sender_id = str(snap.get("userID")    or snap.get("author_id") or "")

    out_dir   = os.path.join(os.getcwd(), "temp", "tikwm")
    os.makedirs(out_dir, exist_ok=True)
    vid_id    = item.get("id") or "video"
    file_path = os.path.join(out_dir, f"{thread_id}_{sender_id}_{vid_id}.mp4")

    try:
        safe_send(bot, snap, "⏳ Đang tải video no-watermark, vui lòng chờ…")
        _download_file(play_url, file_path)

        author  = (item.get("author") or {}).get("nickname") or ""
        title   = (item.get("title") or "")[:80]
        likes   = _fmt_num(item.get("digg_count") or 0)
        plays   = _fmt_num(item.get("play_count")  or 0)
        caption = (
            f"🎥 {title}\n"
            f"👤 {author}  ❤️ {likes}  ▶ {plays}"
        )

        if not _upload_and_reply(bot, snap, file_path, caption, "video"):
            safe_send(bot, snap, f"❌ Upload thất bại.\n🔗 Link trực tiếp: {play_url}")
    finally:
        _cleanup(file_path)

_HELP = (
    "📱 Cách dùng /tt:\n"
    "━━━━━━━━━━━━━━━━━━━━━━\n"
    "/tt <url>                      — Tải video no-watermark\n"
    "/tt info <@username>           — Thông tin tài khoản\n"
    "/tt posts <@username> [n] [c]  — Danh sách video\n"
    "/tt search <từ khoá> [n] [c]   — Tìm kiếm video\n"
    "━━━━━━━━━━━━━━━━━━━━━━\n"
    "n = số lượng (mặc định 6)  •  c = cursor phân trang"
)

def cmd_tiktok(bot: Any, snap: Any, arg: str) -> None:
    raw = (arg or "").strip()
    if not raw:
        safe_send(bot, snap, _HELP)
        return

    lower = raw.lower()
    try:
        if lower.startswith("info ") or lower == "info":
            _handle_info(bot, snap, raw)
        elif lower.startswith("posts ") or lower == "posts":
            _handle_posts(bot, snap, raw)
        elif lower.startswith("search ") or lower == "search":
            _handle_search(bot, snap, raw)
        elif _TT_URL_RE.search(raw):
            _handle_video(bot, snap, raw)
        else:
            safe_send(bot, snap, _HELP)
    except Exception as exc:
        safe_send(bot, snap, f"❌ Lỗi TikTok: {exc}")

COMMANDS = {"tt": cmd_tiktok}
ALIASES  = {"tiktok": "tt"}

HELP_INFO = {
    "tt": {
        "desc":    "Tải video TikTok no-watermark, xem info user, tìm kiếm video.",
        "usage":   "{p}tt <url>  •  {p}tt info <@user>  •  {p}tt search <keyword>",
        "example": "{p}tt https://vm.tiktok.com/xxx\n   {p}tt info @username",
    }
}