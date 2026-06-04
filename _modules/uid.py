from typing import Any

from _modules._common import safe_send, divider, get_thread_id, get_sender_id

def cmd_id(bot: Any, snap: Any, arg: str) -> None:
    try:
        thread_id = get_thread_id(snap)
        sender_id = get_sender_id(snap)
        bot_uid   = bot.dataFB.get("FacebookID", "N/A")

        text = (
            f"🆔 [ THÔNG TIN ID ]\n"
            f"{divider()}\n"
            f"👤 User ID   : {sender_id}\n"
            f"💬 Thread ID : {thread_id}\n"
            f"🤖 Bot UID   : {bot_uid}\n"
            f"{divider()}"
        )
        safe_send(bot, snap, text)
    except Exception as exc:
        safe_send(bot, snap, f"❌ Lỗi lấy ID: {exc}")

COMMANDS = {"id": cmd_id}

HELP_INFO = {
    "id": {
        "desc":    "Hiển thị Thread ID của nhóm/chat hiện tại và User ID của bạn.",
        "usage":   "{p}id",
        "example": "{p}id",
    }
}