
from typing import Any

from _modules._common import safe_send, divider, get_thread_admins, get_thread_participants

def cmd_listqtv(bot: Any, snap: Any, arg: str) -> None:
    from _core._utils import log

    thread_id = str(snap.get("replyToID") or snap.get("thread_id") or snap.get("threadID") or "")
    target = arg.strip()
    if target:
        thread_id = target

    if not thread_id:
        safe_send(bot, snap, "❌ Không xác định được Thread ID.")
        return

    try:
        admin_ids = get_thread_admins(bot.dataFB, thread_id)
        if not admin_ids:
            safe_send(bot, snap,
                "📌 Không tìm thấy quản trị viên hoặc chưa thể lấy dữ liệu nhóm này."
            )
            return

        participants = get_thread_participants(bot.dataFB, thread_id)
        name_map = {member.get("id"): member.get("name") for member in participants}

        lines = []
        for index, uid in enumerate(admin_ids, start=1):
            name = name_map.get(uid) or f"UID: {uid}"
            lines.append(f"{index}. {name} ({uid})")

        header = (
            f"📋 Danh sách {len(admin_ids)} quản trị viên của nhóm:\n"
            f"{divider()}\n"
        )
        safe_send(bot, snap, header + "\n".join(lines))

    except Exception as exc:
        log("err", f"[listqtv] Lỗi lấy danh sách quản trị viên: {exc}")
        safe_send(bot, snap,
            f"⚠️ Không thể lấy danh sách quản trị viên. Vui lòng thử lại sau.\n{exc}"
        )

COMMANDS = {"listqtv": cmd_listqtv}
ALIASES = {"qtv": "listqtv", "listadmin": "listqtv"}