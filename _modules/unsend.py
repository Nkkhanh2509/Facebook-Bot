
from typing import Any
from _modules._common import safe_send, get_thread_id, get_sender_id, is_owner

def cmd_unsend(bot: Any, snap: Any, arg: str) -> None:
    from _core._utils import log
    from _messaging._unsend import func as unsend_message

    sender_id = get_sender_id(snap)

    if bot.admins and sender_id not in bot.admins and not is_owner(bot, snap):
        safe_send(bot, snap, "⛔ Chỉ admin bot mới có thể dùng lệnh này.")
        return

    thread_id = get_thread_id(snap)
    target = bot._last_bot_message.get(thread_id)
    if not target:
        safe_send(bot, snap, "ℹ️ Chưa có tin nào để thu hồi trong thread này.")
        return

    try:
        result = unsend_message(target, bot.dataFB)
        log("unsend", f"Thu hồi tin nhắn ID {target} -> Kết quả: {result}")
        bot._last_bot_message.pop(thread_id, None)
    except Exception as exc:
        log("err", f"[unsend] Lỗi thu hồi tin nhắn: {exc}")
        safe_send(bot, snap, f"❌ Lỗi thu hồi: {exc}")

COMMANDS = {"unsend": cmd_unsend}

HELP_INFO = {
    "unsend": {
        "desc": "Thu hồi (gỡ bỏ) tin nhắn cuối cùng mà bot đã gửi trong chat này.",
        "usage": "{p}unsend",
        "example": "{p}unsend",
    }
}