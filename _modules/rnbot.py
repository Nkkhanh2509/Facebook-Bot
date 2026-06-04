
import time
from typing import Any

from _modules._common import safe_send, divider, is_owner, is_admin, get_thread_id

_DEFAULT_NAME = "Bot"

def _build_nickname(prefix: str, name: str) -> str:
    return f"[ {prefix} ] • {name}"

def _change_nick(dataFB: dict, thread_id: str, bot_uid: str, nickname: str) -> dict:
    from _features._thread._changeNickname import func as change_nickname_api
    return change_nickname_api(dataFB, thread_id, bot_uid, nickname)

def _get_all_group_thread_ids(dataFB: dict) -> list[str]:
    from _core._utils import log
    try:
        from _features._thread._all_thread_data import func as get_threads
        result = get_threads(dataFB, bypass_cache=True)
        thread_ids = result.get("dataAllThread", {}).get("threadIDList", [])
        return [str(tid) for tid in thread_ids if tid]
    except Exception as exc:
        log("err", f"[rnbot] Lỗi lấy danh sách thread: {exc}")
        return []

def cmd_rnbot(bot: Any, snap: Any, arg: str) -> None:
    from _core._utils import log

    if not is_admin(bot, snap):
        safe_send(bot, snap, "🚫 Chỉ admin bot mới có thể dùng lệnh này.")
        return

    prefix   = bot.prefix
    bot_uid  = str(bot.dataFB.get("FacebookID", ""))
    bot_name = bot.config.get("botName", _DEFAULT_NAME)
    parts    = arg.strip().split(maxsplit=1) if arg.strip() else []

    if parts and parts[0].lower() == "all":
        if not is_owner(bot, snap):
            safe_send(bot, snap, "🚫 Chỉ owner mới có thể đổi tên bot trong tất cả nhóm.")
            return

        custom_name = parts[1].strip() if len(parts) > 1 else bot_name
        nickname    = _build_nickname(prefix, custom_name)

        safe_send(bot, snap, f"⏳ Đang lấy danh sách nhóm và đổi tên…\nNickname mới: {nickname}")

        thread_ids = _get_all_group_thread_ids(bot.dataFB)
        if not thread_ids:
            safe_send(bot, snap, "❌ Không lấy được danh sách nhóm hoặc bot chưa có nhóm nào.")
            return

        success_count = 0
        fail_count    = 0
        for tid in thread_ids:
            try:
                res = _change_nick(bot.dataFB, tid, bot_uid, nickname)
                if res.get("status") == "success":
                    success_count += 1
                else:
                    fail_count += 1
                    log("warn", f"[rnbot] Lỗi đổi nick thread {tid}: {res.get('message')}")
                time.sleep(0.8)
            except Exception as exc:
                fail_count += 1
                log("err", f"[rnbot] Exception thread {tid}: {exc}")

        safe_send(bot, snap,
            f"✅ Hoàn tất đổi tên bot trong {success_count}/{len(thread_ids)} nhóm.\n"
            f"{'❌ ' + str(fail_count) + ' nhóm thất bại.' if fail_count else ''}"
        )

    elif parts and parts[0].lower() == "reset":
        if not is_owner(bot, snap):
            safe_send(bot, snap, "🚫 Chỉ owner mới có thể reset tên bot.")
            return

        nickname = _build_nickname(prefix, bot_name)
        do_all   = len(parts) > 1 and parts[1].strip().lower() == "all"

        if do_all:
            safe_send(bot, snap, f"⏳ Đang reset tên bot trong tất cả nhóm…\nNickname: {nickname}")
            thread_ids = _get_all_group_thread_ids(bot.dataFB)
            if not thread_ids:
                safe_send(bot, snap, "❌ Không lấy được danh sách nhóm.")
                return

            success_count = 0
            for tid in thread_ids:
                try:
                    res = _change_nick(bot.dataFB, tid, bot_uid, nickname)
                    if res.get("status") == "success":
                        success_count += 1
                    time.sleep(0.8)
                except Exception as exc:
                    log("err", f"[rnbot reset all] Exception thread {tid}: {exc}")

            safe_send(bot, snap, f"✅ Đã reset tên về mặc định trong {success_count}/{len(thread_ids)} nhóm.")
        else:
            thread_id = get_thread_id(snap)
            try:
                res = _change_nick(bot.dataFB, thread_id, bot_uid, nickname)
                if res.get("status") == "success":
                    safe_send(bot, snap, f"✅ Đã reset tên bot về: {nickname}")
                else:
                    safe_send(bot, snap, f"❌ Thất bại: {res.get('message', 'Lỗi không xác định.')}")
            except Exception as exc:
                safe_send(bot, snap, f"❌ Lỗi: {exc}")

    else:
        if not arg.strip():
            safe_send(bot, snap,
                f"💡 Cách dùng:\n"
                f"{divider()}\n"
                f"  {prefix}rnbot <tên>        — Đổi tên nhóm hiện tại\n"
                f"  {prefix}rnbot all <tên>    — Đổi tên tất cả nhóm (owner)\n"
                f"  {prefix}rnbot reset        — Reset tên mặc định (owner)\n"
                f"  {prefix}rnbot reset all    — Reset tất cả nhóm (owner)"
            )
            return

        custom_name = arg.strip()
        nickname    = _build_nickname(prefix, custom_name)
        thread_id   = get_thread_id(snap)

        try:
            res = _change_nick(bot.dataFB, thread_id, bot_uid, nickname)
            if res.get("status") == "success":
                safe_send(bot, snap,
                    f"✅ Đã đổi tên bot thành công!\n"
                    f"{divider()}\n"
                    f"📛 Tên mới: {nickname}"
                )
            else:
                safe_send(bot, snap,
                    f"❌ Đổi tên thất bại.\n"
                    f"Chi tiết: {res.get('message', 'Lỗi không xác định.')}"
                )
        except Exception as exc:
            log("err", f"[rnbot] {exc}")
            safe_send(bot, snap, f"❌ Lỗi không mong muốn: {exc}")

COMMANDS = {"rnbot": cmd_rnbot}

ALIASES = {"rn": "rnbot"}

HELP_INFO = {
    "rnbot": {
        "desc": (
            "Đổi biệt danh (nickname) của bot trong nhóm chat.\n"
            "   Format: [ {prefix} ] • {tên}"
        ),
        "usage": (
            "{p}rnbot <tên>         — Đổi tên nhóm hiện tại\n"
            "   {p}rnbot all <tên>     — Đổi tên tất cả nhóm (owner)\n"
            "   {p}rnbot reset         — Đặt lại tên mặc định\n"
            "   {p}rnbot reset all     — Đặt lại tất cả nhóm (owner)"
        ),
        "example": "{p}rnbot Minato Bot\n   {p}rnbot all",
    }
}