
import json
from pathlib import Path
from typing import Any

from _modules._common import safe_send, divider, is_admin, is_thread_admin

_DATA_FILE = Path(__file__).resolve().parent.parent / "temp" / "qtvonly.json"

def _load() -> set[str]:
    try:
        if _DATA_FILE.exists():
            data = json.loads(_DATA_FILE.read_text(encoding="utf-8"))
            return set(str(t) for t in data.get("threadIDs", []))
    except Exception:
        pass
    return set()

def _save(thread_ids: set[str]) -> None:
    _DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    _DATA_FILE.write_text(
        json.dumps({"threadIDs": sorted(thread_ids)}, indent=4, ensure_ascii=False),
        encoding="utf-8",
    )

def is_qtv_only(thread_id: str) -> bool:
    return str(thread_id) in _load()

def cmd_qtvonly(bot: Any, snap: Any, arg: str) -> None:
    from _core._utils import log

    if not (is_admin(bot, snap) or is_thread_admin(bot, snap)):
        safe_send(bot, snap, "🚫 Chỉ admin bot hoặc quản trị viên nhóm mới có thể dùng lệnh này.")
        return

    thread_id = str(snap.get("replyToID") or snap.get("thread_id") or snap.get("threadID") or "")
    if not thread_id:
        safe_send(bot, snap, "❌ Không xác định được Thread ID.")
        return

    sub = arg.strip().lower()

    if sub == "status":
        active = is_qtv_only(thread_id)
        safe_send(bot, snap,
            f"📊 Trạng thái chế độ Only:\n"
            f"{divider()}\n"
            f"💬 Thread: {thread_id}\n"
            f"🔒 Chế độ: {'🟢 Đang BẬT' if active else '🔴 Đang TẮT'}\n"
            f"{divider()}\n"
            f"{'Chỉ admin bot hoặc quản trị viên nhóm mới dùng được lệnh.' if active else 'Tất cả thành viên có thể dùng lệnh.'}"
        )
        return

    threads = _load()
    if thread_id in threads:
        threads.discard(thread_id)
        _save(threads)
        log("bot", f"[qtvonly] Tắt only-mode tại thread {thread_id}")
        safe_send(bot, snap,
            f"🔓 Đã TẮT chế độ Only.\n"
            f"👥 Tất cả thành viên có thể dùng lệnh bot trong nhóm này."
        )
    else:
        threads.add(thread_id)
        _save(threads)
        log("bot", f"[qtvonly] Bật only-mode tại thread {thread_id}")
        safe_send(bot, snap,
            f"🔒 Đã BẬT chế độ Only.\n"
            f"👮 Chỉ admin bot hoặc quản trị viên nhóm mới được dùng lệnh trong nhóm này.\n"
            f"{divider()}\n"
            f"💡 Dùng {bot.prefix}qtvonly để tắt."
        )

COMMANDS = {"qtvonly": cmd_qtvonly}

ALIASES = {"only": "qtvonly"}

HELP_INFO = {
    "qtvonly": {
        "desc": (
            "Bật/Tắt chế độ 'chỉ admin bot' trong nhóm.\n"
            "   Khi bật: thành viên thường KHÔNG thể dùng lệnh bot."
        ),
        "usage":   "{p}qtvonly\n   {p}qtvonly status",
        "example": "{p}qtvonly\n   {p}qtvonly status",
    }
}