import importlib
from pathlib import Path
from typing import Any

from _modules._common import safe_send, divider

_DEFAULT_HELP: dict = {
    "sys": {
        "desc":    "Xem thông tin hệ thống, uptime, RAM, Python version.",
        "usage":   "{p}sys",
        "example": "{p}sys",
    },
    "menu": {
        "desc":    "Hiển thị toàn bộ danh sách lệnh bot đang hỗ trợ.",
        "usage":   "{p}menu",
        "example": "{p}menu",
    },
    "help": {
        "desc":    "Tra cứu hướng dẫn sử dụng chi tiết của một lệnh.",
        "usage":   "{p}help <tên lệnh>",
        "example": "{p}help ping",
    },
    "ping": {
        "desc":    "Kiểm tra bot còn sống không và đo thời gian phản hồi.",
        "usage":   "{p}ping",
        "example": "{p}ping",
    },
    "id": {
        "desc":    "Hiển thị Thread ID của nhóm/chat và User ID của bạn.",
        "usage":   "{p}id",
        "example": "{p}id",
    },
    "reload": {
        "desc":    "Hot-reload một hoặc toàn bộ module lệnh. Chỉ dành cho owner.",
        "usage":   "{p}reload <tên_module | all>",
        "example": "{p}reload system\n   {p}reload all",
    },
    "echo": {
        "desc":    "Bot lặp lại nội dung bạn nhập phía sau lệnh.",
        "usage":   "{p}echo <nội dung>",
        "example": "{p}echo Xin chào!",
    },
    "unsend": {
        "desc":    "Thu hồi tin nhắn cuối cùng bot đã gửi trong chat này.",
        "usage":   "{p}unsend",
        "example": "{p}unsend",
    },
    "search": {
        "desc":    "Tìm kiếm người dùng Facebook theo tên.",
        "usage":   "{p}search <từ khóa>",
        "example": "{p}search Nguyễn Văn A",
    },
}

def _collect_help_info() -> dict:
    merged = dict(_DEFAULT_HELP)
    modules_dir = Path(__file__).resolve().parent

    for py_file in modules_dir.glob("*.py"):
        stem = py_file.stem
        if stem.startswith("_") or stem == "help":
            continue
        try:
            mod = importlib.import_module(f"_modules.{stem}")
            hi = getattr(mod, "HELP_INFO", None)
            if isinstance(hi, dict):
                merged.update(hi)
        except Exception:
            pass

    return merged

def cmd_help(bot: Any, snap: Any, arg: str) -> None:
    prefix = bot.prefix

    if not arg:
        help_db = _collect_help_info()
        known   = sorted(help_db.keys())
        hint    = "  " + "\n  ".join(f"{prefix}{k}" for k in known)
        safe_send(bot, snap,
            f"❓ Dùng {prefix}help <tên lệnh> để tra cứu.\n"
            f"Ví dụ: {prefix}help sys\n\n"
            f"📚 Lệnh có tài liệu:\n{hint}"
        )
        return

    target   = arg.lower().strip()
    help_db  = _collect_help_info()
    info     = help_db.get(target)

    if info is None:
        suggestions = [k for k in help_db if target in k or k in target]
        if suggestions:
            hint = ", ".join(f"{prefix}{s}" for s in suggestions)
            safe_send(bot, snap,
                f"❌ Không tìm thấy lệnh '{prefix}{target}'.\n"
                f"💡 Ý bạn là: {hint}?\n"
                f"Xem tất cả: {prefix}menu"
            )
        else:
            safe_send(bot, snap,
                f"❌ Không tìm thấy lệnh '{prefix}{target}'.\n"
                f"Gõ {prefix}menu để xem toàn bộ lệnh."
            )
        return

    usage   = info["usage"].replace("{p}", prefix)
    example = info["example"].replace("{p}", prefix)

    text = (
        f"ℹ️ [ TRỢ GIÚP: {prefix}{target} ]\n"
        f"{divider()}\n"
        f"📝 Mô tả:\n   {info['desc']}\n\n"
        f"💡 Cú pháp:\n   {usage}\n\n"
        f"📌 Ví dụ:\n   {example}\n"
        f"{divider()}"
    )
    safe_send(bot, snap, text)

COMMANDS = {"help": cmd_help}

ALIASES = {"?": "help"}

HELP_INFO = {
    "help": _DEFAULT_HELP["help"],
}