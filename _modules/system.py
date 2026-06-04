
import platform
from datetime import datetime
from typing import Any

from _modules._common import get_uptime, get_memory_mb, safe_send, divider

def cmd_sys(bot: Any, snap: Any, arg: str) -> None:
    from _core._utils import log

    uid        = bot.dataFB.get("FacebookID", "N/A")
    prefix     = bot.prefix
    cmd_count  = len(bot._handlers)
    os_info    = f"{platform.system()} {platform.release()}"
    py_version = platform.python_version()
    uptime_str = get_uptime()
    mem_mb     = get_memory_mb()

    try:
        from _core._image_generator import generate_stats_card
        log("bot", "Đang render ảnh hệ thống…")
        img_path = generate_stats_card(
            uptime_str=uptime_str,
            uid=uid,
            prefix=prefix,
            cmd_count=cmd_count,
            os_info=os_info,
            py_version=py_version,
            mem_mb=mem_mb,
        )
        bot._send_photo(snap, img_path, "⚙️ [ THÔNG TIN HỆ THỐNG BOT ]")
        return
    except Exception as exc:
        log("warn", f"Không render được ảnh sys: {exc} – fallback text.")

    text = (
        f"⚙️ [ THÔNG TIN HỆ THỐNG ]\n"
        f"{divider()}\n"
        f"🤖 UID Bot  : {uid}\n"
        f"⚡ Prefix   : '{prefix}'\n"
        f"⏱️ Uptime   : {uptime_str}\n"
        f"📂 Lệnh nạp : {cmd_count} commands\n"
        f"💻 OS       : {os_info}\n"
        f"🐍 Python   : {py_version}\n"
        f"🧠 RAM dùng : {mem_mb}\n"
        f"🕐 Thời gian : {datetime.now():%d/%m/%Y %H:%M:%S}\n"
        f"{divider()}"
    )
    safe_send(bot, snap, text)

COMMANDS = {"sys": cmd_sys}

ALIASES = {
    "thongtin": "sys",
    "info":     "sys",
}