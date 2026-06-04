
import time
from typing import Any

from _modules._common import get_uptime, safe_send

def cmd_ping(bot: Any, snap: Any, arg: str) -> None:
    t0 = time.perf_counter()
    try:
        bot._reply(snap, "🏓 Pong!")
        elapsed_ms = (time.perf_counter() - t0) * 1000
        bot._reply(snap, f"⚡ Độ trễ: {elapsed_ms:.1f} ms | Uptime: {get_uptime()}")
    except Exception as exc:
        safe_send(bot, snap, f"❌ Ping lỗi: {exc}")

COMMANDS = {"ping": cmd_ping}

HELP_INFO = {
    "ping": {
        "desc":    "Kiểm tra bot còn sống không và đo thời gian phản hồi.",
        "usage":   "{p}ping",
        "example": "{p}ping",
    }
}