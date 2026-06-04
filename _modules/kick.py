
import time
from typing import Any

from _modules._common import safe_send, divider, is_owner, get_thread_id, get_sender_id, get_thread_members, is_admin, is_thread_admin

def _kick_user(dataFB: dict, thread_id: str, user_id: str) -> dict:
    from _features._thread._removeUser import func as remove_user
    return remove_user(dataFB, thread_id, user_id)

_get_members = get_thread_members

def _parse_mentions(snap: Any) -> list[str]:
    raw = snap.get("mentions") or {}

    if isinstance(raw, dict):

        uids = [str(k) for k in raw.keys() if k]
        return uids

    if isinstance(raw, list):
        result = []
        for item in raw:
            if isinstance(item, dict):
                uid = str(item.get("u") or item.get("uid") or item.get("id") or "")
                if uid:
                    result.append(uid)
            elif item:
                result.append(str(item))
        return result

    return []

def _parse_reply_uid(snap: Any) -> str | None:
    reply = snap.get("replyObject") or snap.get("reply") or {}
    return str(reply.get("senderID") or reply.get("ownerID") or "").strip() or None

def cmd_kick(bot: Any, snap: Any, arg: str) -> None:
    from _core._utils import log

    thread_id = get_thread_id(snap)
    sender_id = get_sender_id(snap)
    bot_uid   = str(bot.dataFB.get("FacebookID", ""))
    prefix    = bot.prefix

    if arg.strip().lower() != "all" and not (is_admin(bot, snap) or is_thread_admin(bot, snap)):
        safe_send(bot, snap, "🚫 Chỉ admin bot hoặc quản trị viên nhóm mới có thể dùng lệnh kick.")
        return

    if arg.strip().lower() == "all":
        if not is_owner(bot, snap):
            safe_send(bot, snap, "🚫 Chỉ owner mới có thể dùng /kick all.")
            return

        safe_send(bot, snap, "⏳ Đang lấy danh sách thành viên…")
        members = _get_members(bot.dataFB, thread_id)

        if not members:
            safe_send(bot, snap, "❌ Không lấy được danh sách thành viên hoặc nhóm trống.")
            return

        targets = [uid for uid in members if uid not in (bot_uid, sender_id)]

        if not targets:
            safe_send(bot, snap, "ℹ️ Không có thành viên nào để kick.")
            return

        safe_send(bot, snap,
            f"⚠️ Bắt đầu kick {len(targets)} thành viên…\n"
            f"{divider()}"
        )

        success_list, fail_list = [], []
        for uid in targets:
            try:
                res = _kick_user(bot.dataFB, thread_id, uid)
                if res.get("status") == "success":
                    success_list.append(uid)
                else:
                    fail_list.append((uid, res.get("message", "?")))
                    log("warn", f"[kick all] Không kick được {uid}: {res.get('message')}")
            except Exception as exc:
                fail_list.append((uid, str(exc)))
                log("err", f"[kick all] Exception uid={uid}: {exc}")
            time.sleep(1.0)

        lines = [f"✅ Đã kick {len(success_list)}/{len(targets)} thành viên."]
        if fail_list:
            lines.append(f"❌ Thất bại ({len(fail_list)}):")
            for uid, reason in fail_list[:5]:
                lines.append(f"  • {uid}: {reason}")
            if len(fail_list) > 5:
                lines.append(f"  … và {len(fail_list) - 5} thất bại khác.")
        safe_send(bot, snap, "\n".join(lines))
        return

    mention_uids = _parse_mentions(snap)

    if not mention_uids and arg.strip() and arg.strip().isdigit():
        mention_uids = [arg.strip()]

    if not mention_uids and arg.strip() and arg.strip().lower() != "all":
        try:
            from _features._facebook import _search as fb_search

            query = arg.strip().lstrip("@").strip()
            if not query:
                pass
            else:
                res   = fb_search.func(bot.dataFB, query)
                users = res.get("searchResultsDict") if isinstance(res, dict) else None
                if users:
                    members = _get_members(bot.dataFB, thread_id)
                    valid_users = [u for u in users if str(u.get("id")) in members]

                    if len(valid_users) == 1:
                        mention_uids = [str(valid_users[0].get("id"))]
                    elif len(valid_users) > 1:
                        shown = valid_users[:8]
                        lines = [f"❓ Tìm thấy {len(valid_users)} người trong nhóm với tên '{query}':"]
                        for idx, u in enumerate(shown, 1):
                            lines.append(f"  {idx}. {u.get('name')} (UID: {u.get('id')})")
                        if len(valid_users) > 8:
                            lines.append(f"  … và {len(valid_users) - 8} kết quả khác.")
                        lines.append(f"\n💡 Dùng: {prefix}kick <UID> để kick đúng người.")
                        lines.append(f"    Ví dụ: {prefix}kick {shown[0].get('id')}")
                        safe_send(bot, snap, "\n".join(lines))
                        return
                    else:

                        if len(users) == 1:
                            mention_uids = [str(users[0].get("id"))]
                        else:
                            shown = users[:8]
                            lines = [f"❓ Tìm thấy {len(users)} người với tên '{query}' (nhưng không ai trong nhóm này):"]
                            for idx, u in enumerate(shown, 1):
                                lines.append(f"  {idx}. {u.get('name')} (UID: {u.get('id')})")
                            if len(users) > 8:
                                lines.append(f"  … và {len(users) - 8} kết quả khác.")
                            lines.append(f"\n💡 Dùng: {prefix}kick <UID> để kick đúng người.")
                            lines.append(f"    Ví dụ: {prefix}kick {shown[0].get('id')}")
                            safe_send(bot, snap, "\n".join(lines))
                            return
        except Exception:
            pass

    if mention_uids:
        results = {"ok": [], "fail": []}
        for uid in mention_uids:
            if uid == bot_uid:
                safe_send(bot, snap, "😅 Không thể tự kick chính mình.")
                continue
            try:
                res = _kick_user(bot.dataFB, thread_id, uid)
                if res.get("status") == "success":
                    results["ok"].append(uid)
                else:
                    results["fail"].append((uid, res.get("message", "?")))
                    log("warn", f"[kick mention] {uid}: {res.get('message')}")
            except Exception as exc:
                results["fail"].append((uid, str(exc)))
            time.sleep(1.0)

        lines = []
        if results["ok"]:
            lines.append(f"✅ Đã kick {len(results['ok'])} người thành công.")
        if results["fail"]:
            for uid, reason in results["fail"]:
                lines.append(f"❌ Không kick được {uid}:\n   {reason}")
        if lines:
            safe_send(bot, snap, "\n".join(lines))
        return

    reply_uid = _parse_reply_uid(snap)
    if reply_uid:
        if reply_uid == bot_uid:
            safe_send(bot, snap, "😅 Không thể tự kick chính mình.")
            return
        try:
            res = _kick_user(bot.dataFB, thread_id, reply_uid)
            if res.get("status") == "success":
                safe_send(bot, snap, f"✅ Đã kick {reply_uid} khỏi nhóm.")
            else:
                safe_send(bot, snap,
                    f"❌ Không kick được.\n"
                    f"Lý do: {res.get('message', 'Lỗi không xác định.')}\n"
                    f"💡 Đảm bảo bot đang là quản trị viên của nhóm."
                )
        except Exception as exc:
            log("err", f"[kick reply] {exc}")
            safe_send(bot, snap, f"❌ Lỗi: {exc}")
        return

    safe_send(bot, snap,
        f"❓ Cách dùng lệnh kick:\n"
        f"{divider()}\n"
        f"  {prefix}kick @tag       — Kick người được tag\n"
        f"  {prefix}kick            — Reply tin nhắn ai → kick người đó\n"
        f"  {prefix}kick all        — Kick tất cả (chỉ owner)\n"
        f"{divider()}\n"
        f"⚠️ Bot phải là quản trị viên của nhóm."
    )

COMMANDS = {"kick": cmd_kick}

HELP_INFO = {
    "kick": {
        "desc": (
            "Xoá thành viên khỏi nhóm chat.\n"
            "   Bot phải là quản trị viên của nhóm."
        ),
        "usage": (
            "{p}kick @tag1 @tag2   — Kick người được tag\n"
            "   {p}kick              — Reply tin nhắn → kick người đó\n"
            "   {p}kick all          — Kick tất cả (chỉ owner)"
        ),
        "example": "{p}kick @Nguyễn Văn A\n   {p}kick all",
    }
}