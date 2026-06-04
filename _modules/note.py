
from typing import Any
from _modules._common import safe_send, divider, is_owner
from _messaging import _createNotes

def cmd_note(bot: Any, snap: Any, arg: str) -> None:
    if not is_owner(bot, snap):
        safe_send(bot, snap, "🚫 Chỉ owner mới có thể dùng lệnh /note.")
        return

    args = arg.strip().split(" ", 1)
    action = args[0].lower() if args[0] else ""
    content = args[1].strip() if len(args) > 1 else ""

    if not action:
        safe_send(bot, snap,
            f"❓ Cách dùng lệnh note:\n"
            f"{divider()}\n"
            f"  {bot.prefix}note check            — Xem note hiện tại\n"
            f"  {bot.prefix}note create <text>  — Tạo note mới\n"
            f"  {bot.prefix}note delete <ID>    — Xoá note theo ID\n"
            f"  {bot.prefix}note recreate <ID> | <text> — Xoá note cũ & tạo mới\n"
        )
        return

    if action == "check":
        res = _createNotes.func(bot.dataFB, action="check")
        if res.get("success"):
            data = res.get("data")
            if data:
                safe_send(bot, snap, f"📝 Note hiện tại:\nID: {data.get('id')}\nNội dung: {data.get('text')}")
            else:
                safe_send(bot, snap, "ℹ️ Bot hiện không có note nào.")
        else:
            safe_send(bot, snap, f"❌ Lỗi: {res.get('messages')}")

    elif action == "create":
        if not content:
            safe_send(bot, snap, "❌ Vui lòng nhập nội dung note.\nVí dụ: /note create Hello world")
            return
        res = _createNotes.func(bot.dataFB, action="create", text=content)
        if res.get("success"):
            safe_send(bot, snap, "✅ Đã tạo note thành công.")
        else:
            safe_send(bot, snap, f"❌ Lỗi: {res.get('messages')}")

    elif action == "delete":
        if not content:
            safe_send(bot, snap, "❌ Vui lòng nhập ID note.\nVí dụ: /note delete 123456789")
            return
        res = _createNotes.func(bot.dataFB, action="delete", noteID=content)
        if res.get("success"):
            safe_send(bot, snap, f"✅ Đã xoá note {content}.")
        else:
            safe_send(bot, snap, f"❌ Lỗi: {res.get('messages')}")

    elif action == "recreate":
        if "|" not in content:
            safe_send(bot, snap, "❌ Sai cú pháp. Dùng: /note recreate <old_id> | <new_text>")
            return
        parts = content.split("|", 1)
        old_id = parts[0].strip()
        new_text = parts[1].strip()

        res = _createNotes.func(bot.dataFB, action="recreate", oldNoteID=old_id, newText=new_text)
        if res.get("success"):
            safe_send(bot, snap, "✅ Đã tạo lại note thành công.")
        else:
            safe_send(bot, snap, f"❌ Lỗi: {res.get('messages')}")

    else:
        safe_send(bot, snap, f"❌ Không rõ hành động '{action}'. Dùng /note để xem hướng dẫn.")

COMMANDS = {"note": cmd_note}

HELP_INFO = {
    "note": {
        "desc": "Quản lý ghi chú của bot (chỉ dành cho owner).",
        "usage": (
            "{p}note check\n"
            "   {p}note create <text>\n"
            "   {p}note delete <ID>\n"
            "   {p}note recreate <ID> | <text>"
        ),
        "example": "{p}note create Đang onl",
    }
}