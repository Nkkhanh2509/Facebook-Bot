
from __future__ import annotations

import os
import time
from typing import Any

from _modules._common import safe_send, divider

_DEDUP_TTL = 4.0
_recent_hits: dict[str, float] = {}

def _get_snap_key(snap: Any) -> str:
    if isinstance(snap, dict):
        for k in ("messageID", "msg_id", "message_id", "mid"):
            v = snap.get(k)
            if v:
                return str(v)
        sender = snap.get("userID") or snap.get("author_id") or snap.get("senderID") or "?"
        ts     = snap.get("timestamp") or snap.get("time") or int(time.time() * 1000)
        return f"{sender}:{ts}"

    for attr in ("messageID", "msg_id", "mid"):
        v = getattr(snap, attr, None)
        if v:
            return str(v)
    return str(int(time.time() * 1000))

def _is_duplicate(snap: Any) -> bool:
    now = time.time()

    expired = [k for k, t in _recent_hits.items() if now - t > _DEDUP_TTL]
    for k in expired:
        _recent_hits.pop(k, None)

    key = _get_snap_key(snap)
    if key in _recent_hits and now - _recent_hits[key] <= _DEDUP_TTL:
        return True
    _recent_hits[key] = now
    return False

def _get_menu_entries(bot: Any) -> list[tuple[str, list[str], str]]:
    handlers: dict[str, Any] = getattr(bot, "_handlers", {}) or {}
    if not isinstance(handlers, dict):
        return []

    amap: dict[str, str] = {}
    try:
        from _modules import alias_map
        amap = dict(alias_map)
    except Exception:
        pass

    alias_set = set(amap.keys())

    help_db: dict[str, str] = {}
    try:
        from _modules.help import _collect_help_info
        raw = _collect_help_info() or {}
        for cmd, info in raw.items():
            if isinstance(info, dict):
                help_db[cmd] = str(info.get("desc", "")).strip()
    except Exception:
        pass

    reverse: dict[str, list[str]] = {}
    for alias, primary in amap.items():
        reverse.setdefault(primary, []).append(alias)

    result = []
    for cmd in sorted(handlers.keys()):

        if not cmd or not isinstance(cmd, str):
            continue
        if cmd.startswith("_"):
            continue
        if cmd in alias_set:
            continue
        handler = handlers[cmd]
        if not callable(handler):
            continue

        aliases = sorted(reverse.get(cmd, []))

        desc = help_db.get(cmd, "").strip()
        if not desc:
            for a in aliases:
                desc = help_db.get(a, "").strip()
                if desc:
                    break
        if not desc:
            desc = "Chưa có mô tả."

        result.append((cmd, aliases, desc))

    return result

def cmd_menu(bot: Any, snap: Any, arg: str) -> None:
    from _core._utils import log

    try:
        if _is_duplicate(snap):
            return
    except Exception:
        pass

    prefix  = getattr(bot, "prefix", "/")
    entries = _get_menu_entries(bot)

    if not entries:
        safe_send(bot, snap,
            f"📋 [ MENU LỆNH BOT ]\n{divider()}\n"
            "Không tìm thấy lệnh hợp lệ nào.\n"
            f"{divider()}"
        )
        return

    total_cmds    = len(entries)
    total_aliases = sum(len(a) for _, a, _ in entries)

    img_paths: list[str] = []
    try:
        from _core._image_generator import generate_menu_cards
        log("bot", f"Đang render menu ảnh ({total_cmds} lệnh, ~{(total_cmds+11)//12} trang)…")

        page_cmds  = [entry[0] for entry in entries]
        page_descs = {cmd: desc for cmd, _, desc in entries}

        img_paths = generate_menu_cards(
            page_cmds,
            prefix,
            descriptions=page_descs,
            max_per_page=12,
        )
    except Exception as exc:
        log("warn", f"[menu] render lỗi: {exc} — fallback text")

    if img_paths:
        from _messaging._attachments import func as upload_attachment

        sent_any = False
        try:

            up = upload_attachment(img_paths, bot.dataFB)
            aid = up and up.get("attachmentID")
            if aid:
                caption = (
                    f"📋 MENU LỆNH BOT\n"
                    f"{'─' * 22}\n"
                    f"📦 {total_cmds} lệnh  •  🔗 {total_aliases} alias\n"
                    f"💡 Gõ {prefix}help <lệnh> để xem chi tiết"
                )
                bot._reply(snap, caption, typeAttachment="image", attachmentID=aid)
                sent_any = True
        except Exception as exc:
            log("warn", f"[menu] upload multi lỗi: {exc}")

        if not sent_any and len(img_paths) > 0:
            try:
                from PIL import Image as PILImage

                temp_dir  = os.path.join(os.getcwd(), "temp")
                os.makedirs(temp_dir, exist_ok=True)
                combined  = os.path.join(temp_dir, "menu_combined.png")

                imgs  = [PILImage.open(p).convert("RGB") for p in img_paths]
                max_w = max(im.width  for im in imgs)
                tot_h = sum(im.height for im in imgs)
                out   = PILImage.new("RGB", (max_w, tot_h), (18, 16, 42))
                y_off = 0
                for im in imgs:
                    out.paste(im, (0, y_off))
                    y_off += im.height
                out.save(combined, "PNG")

                up2 = upload_attachment(combined, bot.dataFB)
                aid2 = up2 and up2.get("attachmentID")
                if aid2:
                    caption = (
                        f"📋 MENU LỆNH BOT\n"
                        f"{'─' * 22}\n"
                        f"📦 {total_cmds} lệnh  •  🔗 {total_aliases} alias\n"
                        f"💡 Gõ {prefix}help <lệnh> để xem chi tiết"
                    )
                    bot._reply(snap, caption, typeAttachment="image", attachmentID=aid2)
                    sent_any = True
            except Exception as exc:
                log("warn", f"[menu] ghép ảnh lỗi: {exc}")

        for p in img_paths:
            try:
                if os.path.exists(p):
                    os.remove(p)
            except Exception:
                pass

        if sent_any:
            return

    lines = [f"📋 [ MENU LỆNH BOT ]\n{divider()}"]
    for i, (cmd, aliases, desc) in enumerate(entries, 1):
        alias_str = (
            f"  (alias: {', '.join(f'{prefix}{a}' for a in aliases)})"
            if aliases else ""
        )
        lines.append(f"{i:>2}. {prefix}{cmd} — {desc}{alias_str}")
    lines.append(divider())
    lines.append(f"📦 {total_cmds} lệnh  •  🔗 {total_aliases} alias")
    lines.append(f"💡 {prefix}help <lệnh> để xem chi tiết")
    safe_send(bot, snap, "\n".join(lines))

COMMANDS = {"menu": cmd_menu}
ALIASES  = {"commands": "menu", "cmds": "menu"}

HELP_INFO = {
    "menu": {
        "desc":    "Hiển thị danh sách toàn bộ lệnh bot đang hỗ trợ.",
        "usage":   "{p}menu",
        "example": "{p}menu",
    }
}