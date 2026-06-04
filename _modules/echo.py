
from typing import Any
from _modules._common import safe_send

def cmd_echo(bot: Any, snap: Any, arg: str) -> None:
    if not arg:
        safe_send(bot, snap, f"💡 Cách dùng: {bot.prefix}echo <nội dung>")
        return
    safe_send(bot, snap, arg)

COMMANDS = {"echo": cmd_echo}

HELP_INFO = {
    "echo": {
        "desc": "Bot lặp lại nội dung bạn nhập phía sau lệnh.",
        "usage": "{p}echo <nội dung>",
        "example": "{p}echo Xin chào!",
    }
}