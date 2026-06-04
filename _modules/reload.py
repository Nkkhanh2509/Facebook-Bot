
import traceback
from typing import Any

from _modules._common import safe_send, is_owner

def cmd_reload(bot: Any, snap: Any, arg: str) -> None:
    from _core._utils import log

    if not is_owner(bot, snap):
        safe_send(bot, snap, "🚫 Chỉ owner mới có thể dùng lệnh reload.")
        return

    target = arg.strip().lower() if arg else ""

    if not target:
        safe_send(bot, snap,
            f"⚙️ Cú pháp: {bot.prefix}reload <tên_module | all>\n"
            f"Ví dụ:\n"
            f"  {bot.prefix}reload system\n"
            f"  {bot.prefix}reload all"
        )
        return

    try:
        from _modules import reload_module, reload_all

        if target == "all":
            reload_all(bot._handlers)
            cmd_count = len(bot._handlers)
            safe_send(bot, snap,
                f"✅ Đã reload toàn bộ module thành công.\n"
                f"📂 Tổng lệnh sẵn sàng: {cmd_count}"
            )
            log("boot", f"[reload] Reload all – {cmd_count} lệnh.")
        else:
            ok = reload_module(target, bot._handlers)
            if ok:
                safe_send(bot, snap, f"✅ Module '{target}' đã được reload thành công.")
            else:
                safe_send(bot, snap,
                    f"❌ Reload module '{target}' thất bại.\n"
                    f"Kiểm tra log để xem chi tiết lỗi."
                )

    except Exception as exc:
        log("err", f"[reload] {traceback.format_exc()}")
        safe_send(bot, snap, f"❌ Lỗi không mong muốn khi reload: {exc}")

COMMANDS = {"reload": cmd_reload}

HELP_INFO = {
    "reload": {
        "desc":    "Hot-reload một hoặc toàn bộ module lệnh không cần restart bot. Chỉ dành cho owner.",
        "usage":   "{p}reload <tên_module | all>",
        "example": "{p}reload system\n   {p}reload all",
    }
}