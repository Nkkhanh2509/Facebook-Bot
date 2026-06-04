
from typing import Any
from _modules._common import safe_send

def cmd_search(bot: Any, snap: Any, arg: str) -> None:
    from _features._facebook import _search

    if not arg:
        safe_send(bot, snap, f"💡 Cách dùng: {bot.prefix}search <từ khoá>")
        return

    try:
        res = _search.func(bot.dataFB, arg)
    except Exception as exc:
        safe_send(bot, snap, f"❌ Lỗi tìm kiếm: {exc}")
        return

    users = res.get("searchResultsDict") if isinstance(res, dict) else None
    if not users:
        safe_send(bot, snap, f"🔍 Không tìm thấy kết quả nào cho: {arg}")
        return

    lines = [f"🔍 Kết quả tìm kiếm cho “{arg}”:"]
    for i, u in enumerate(users[:5], 1):
        lines.append(f"{i}. {u.get('name')} — UID: {u.get('id')}")

    safe_send(bot, snap, "\n".join(lines))

COMMANDS = {"search": cmd_search}

HELP_INFO = {
    "search": {
        "desc": "Tìm kiếm người dùng Facebook theo tên hoặc từ khoá.",
        "usage": "{p}search <từ khóa>",
        "example": "{p}search Nguyễn Văn A",
    }
}