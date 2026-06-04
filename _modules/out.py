
from typing import Any
from _modules._common import safe_send, is_admin, is_owner
from _features._thread._removeUser import func as remove_user

def cmd_out(bot: Any, snap: Any, arg: str) -> None:

    if not (is_admin(bot, snap) or is_owner(bot, snap)):
        safe_send(bot, snap, "🚫 Chỉ Admin hoặc Owner mới có thể yêu cầu bot rời nhóm.")
        return

    current_thread_id = str(snap.get("replyToID") or snap.get("thread_id") or snap.get("threadID") or "")
    bot_uid = str(bot.dataFB.get("FacebookID", ""))

    args = arg.strip().split(" ", 1)
    target_thread_id = args[0].strip() if args[0] else ""
    reason = args[1].strip() if len(args) > 1 else ""

    if not target_thread_id:
        if not current_thread_id:
            safe_send(bot, snap, "❌ Không xác định được ID nhóm hiện tại.")
            return

        safe_send(bot, snap, "✅ Đã nhận lệnh out nhóm từ Admin. Tạm biệt mọi người!")

        import time
        time.sleep(1)

        res = remove_user(bot.dataFB, current_thread_id, bot_uid)
        if res.get("status") != "success":
            from _core._utils import log
            log("err", f"[out] Lỗi out nhóm {current_thread_id}: {res}")
        return

    if not target_thread_id.isdigit():
        safe_send(bot, snap, "❌ ID nhóm phải là một dãy số.")
        return

    try:
        from _messaging._send import api as SendEvent
        sender = SendEvent()

        msg = "⛔ Đã nhận lệnh out nhóm từ Admin"
        if reason:
            msg += f", lý do: {reason}"

        sender.send(bot.dataFB, contentSend=msg, threadID=target_thread_id, typeChat=None)

        import time
        time.sleep(1)

        res = remove_user(bot.dataFB, target_thread_id, bot_uid)

        if res.get("status") == "success":
            success_msg = f"✅ Đã out box có ID: {target_thread_id}"
            if reason:
                success_msg += f" với lý do: {reason}"
            safe_send(bot, snap, success_msg)
        else:
            safe_send(bot, snap, f"❌ Lỗi khi cố gắng out nhóm {target_thread_id}: {res.get('message', '?')}")

    except Exception as e:
        safe_send(bot, snap, f"❌ Đã xảy ra lỗi: {e}")

COMMANDS = {"out": cmd_out}
ALIASES = {"leave": "out"}

HELP_INFO = {
    "out": {
        "desc": "Yêu cầu bot tự động rời khỏi nhóm (chỉ Admin/Owner).",
        "usage": (
            "{p}out\n"
            "   {p}out <ID nhóm> <Lý do>"
        ),
        "example": "{p}out\n   {p}out 123456789 Không tương tác",
    }
}