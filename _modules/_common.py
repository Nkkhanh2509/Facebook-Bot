
import os
import time
import json
from datetime import datetime, timedelta
from typing import Any

BOT_START_TIME: float = time.time()

def get_uptime() -> str:
    total = int(time.time() - BOT_START_TIME)
    h, rem = divmod(total, 3600)
    m, s   = divmod(rem, 60)
    parts  = []
    if h: parts.append(f"{h}h")
    if m: parts.append(f"{m}m")
    parts.append(f"{s}s")
    return " ".join(parts)

def safe_send(bot: Any, snap: Any, text: str) -> None:
    try:
        bot._reply(snap, text)
    except Exception as exc:
        from _core._utils import log
        log("err", f"[common] Không thể gửi tin nhắn: {exc}")

def divider(n: int = 26) -> str:
    return "━" * n

def is_owner(bot: Any, snap: Any) -> bool:
    try:
        sender = str(
            snap.get("userID") or
            snap.get("author_id") or
            snap.get("senderID") or
            ""
        )
        if not sender:
            return False
        owner_ids = bot.config.get("ownerID", [])
        if isinstance(owner_ids, str):
            owner_ids = [owner_ids]
        return sender in [str(o) for o in owner_ids]
    except Exception:
        return False

def is_admin(bot: Any, snap: Any) -> bool:
    try:
        sender = str(
            snap.get("userID") or
            snap.get("author_id") or
            snap.get("senderID") or
            ""
        )
        if not sender:
            return False

        if is_owner(bot, snap):
            return True

        admin_ids = bot.config.get("admins", [])
        if isinstance(admin_ids, str):
            admin_ids = [admin_ids]
        admin_ids = [str(a) for a in admin_ids]
        return sender in admin_ids or sender in set(map(str, getattr(bot, "admins", [])))
    except Exception:
        return False

def get_sender_role(bot: Any, snap: Any) -> str:
    sender = get_sender_id(snap)
    if sender == str(bot.dataFB.get("FacebookID") or ""):
        return "bot"
    if is_owner(bot, snap):
        return "owner"
    if is_admin(bot, snap):
        return "admin"
    return "user"

def is_user_message(bot: Any, snap: Any) -> bool:
    return get_sender_role(bot, snap) == "user"

def get_thread_admins(dataFB: dict, thread_id: str) -> list[str]:
    try:
        from _features._thread._all_thread_data import func as get_threads

        thread_id = str(thread_id or "")
        result = get_threads(dataFB)
        data = result.get("dataGet")
        if not data:
            return []

        payload = json.loads(data)
        nodes = payload["o0"]["data"]["viewer"]["message_threads"]["nodes"]
        for thread in nodes:
            tid = str(thread.get("thread_key", {}).get("thread_fbid") or "")
            if tid == thread_id:
                admins = thread.get("thread_admins") or []
                return [str(admin.get("id")) for admin in admins if admin.get("id")]
    except Exception:
        pass
    return []

def is_thread_admin(bot: Any, snap: Any) -> bool:
    try:
        sender_id = str(
            snap.get("userID") or
            snap.get("author_id") or
            snap.get("senderID") or
            ""
        )
        thread_id = str(
            snap.get("replyToID") or
            snap.get("thread_id") or
            snap.get("threadID") or
            ""
        )
        if not sender_id or not thread_id:
            return False
        return sender_id in get_thread_admins(bot.dataFB, thread_id)
    except Exception:
        return False

def get_memory_mb() -> str:
    try:
        import psutil
        mb = psutil.Process(os.getpid()).memory_info().rss / 1024 / 1024
        return f"{mb:.1f} MB"
    except ImportError:
        return "N/A (pip install psutil)"
    except Exception:
        return "N/A"

def get_thread_id(snap: Any) -> str:
    return str(
        snap.get("replyToID")
        or snap.get("thread_id")
        or snap.get("threadID")
        or ""
    ) or "N/A"

def get_sender_id(snap: Any) -> str:
    return str(
        snap.get("userID")
        or snap.get("author_id")
        or snap.get("senderID")
        or ""
    ) or "N/A"

def build_profile_link(user_id: str) -> str:
    user_id = str(user_id or "").strip()
    if not user_id:
        return "N/A"
    return f"https://www.facebook.com/profile.php?id={user_id}"

def get_thread_participants(dataFB: dict, thread_id: str) -> list[dict[str, str]]:
    from _core._utils import log
    try:
        from _features._thread._all_thread_data import func as get_threads
        result = get_threads(dataFB)
        nodes = result.get("dataGet")
        if not nodes:
            return []

        data = json.loads(nodes)
        threads = data["o0"]["data"]["viewer"]["message_threads"]["nodes"]

        for t in threads:
            tid = str(t.get("thread_key", {}).get("thread_fbid", ""))
            if tid == str(thread_id):
                edges = t.get("all_participants", {}).get("edges", [])
                members = []
                for edge in edges:
                    actor = edge.get("node", {}).get("messaging_actor") or {}
                    user_id = str(actor.get("id") or "")
                    members.append({
                        "id": user_id,
                        "name": str(actor.get("name") or "Không tên"),
                        "profileUrl": str(actor.get("url") or build_profile_link(user_id)),
                    })
                return members
        return []
    except Exception as exc:
        log("err", f"[common] Lỗi lấy participant list: {exc}")
        return []

def get_thread_info(dataFB: dict, thread_id: str) -> dict[str, str]:
    from _core._utils import log
    try:
        from _features._thread._all_thread_data import func as get_threads
        result = get_threads(dataFB)
        nodes = result.get("dataGet")
        if not nodes:
            return {}

        data = json.loads(nodes)
        threads = data["o0"]["data"]["viewer"]["message_threads"]["nodes"]

        for t in threads:
            tid = str(t.get("thread_key", {}).get("thread_fbid", ""))
            if tid == str(thread_id):
                return {
                    "name": str(t.get("name") or "Unnamed thread"),
                    "memberCount": str(len(t.get("all_participants", {}).get("edges", []))),
                    "joinableMode": "Bật" if t.get("joinable_mode", {}).get("mode") != "0" else "Tắt",
                    "urlJoinableThread": str(t.get("joinable_mode", {}).get("link") or "Không có"),
                }
        return {}
    except Exception as exc:
        log("err", f"[common] Lỗi lấy thread info: {exc}")
        return {}

def get_thread_members(dataFB: dict, thread_id: str) -> list[str]:
    participants = get_thread_participants(dataFB, thread_id)
    return [member["id"] for member in participants if member.get("id")]