
import json
import time
from typing import Any
from _modules._common import safe_send, divider, is_owner
from _core._utils import formAll, mainRequests, perform_main_request, human_sleep

PENDING_SESSIONS = {}

def get_pending_threads(bot, tags):
    try:
        dataForm = formAll(bot.dataFB, requireGraphql=0)
        dataForm["queries"] = json.dumps({
            "o0": {
                "doc_id": "3336396659757871",
                "query_params": {
                    "limit": 100,
                    "before": None,
                    "tags": tags,
                    "includeDeliveryReceipts": False,
                    "includeSeqID": False,
                }
            }
        })
        human_sleep(0.2, 0.6)
        req = mainRequests("https://www.facebook.com/api/graphqlbatch/", dataForm, bot.dataFB["cookieFacebook"])
        status, raw = perform_main_request(req, method="post")
        if not status or not raw:
            return []

        from _features._thread._all_thread_data import _parse_graphqlbatch_response
        parsed = _parse_graphqlbatch_response(raw)
        nodes = parsed["o0"]["data"]["viewer"]["message_threads"]["nodes"]

        threads = []
        for n in nodes:
            tkey = n.get("thread_key", {})
            thread_fbid = tkey.get("thread_fbid")
            other_user_id = tkey.get("other_user_id")

            tid = thread_fbid if thread_fbid else other_user_id
            is_group = bool(thread_fbid)
            name = n.get("name")
            if not name:
                name = "Nhóm không tên" if is_group else "Người dùng"

            if tid:
                threads.append({
                    "threadID": str(tid),
                    "name": name,
                    "isGroup": is_group
                })
        return threads
    except Exception as e:
        from _core._utils import log
        log("err", f"[pending] get_pending_threads error: {e}")
        return []

def cmd_pending(bot: Any, snap: Any, arg: str) -> None:
    if not is_owner(bot, snap):
        safe_send(bot, snap, "🚫 Lệnh pending chỉ dành cho owner.")
        return

    sender_id = str(snap.get("userID") or snap.get("author_id") or snap.get("senderID") or "")
    if not sender_id:
        return

    args = arg.strip().split()
    action = args[0].lower() if args else ""

    if not action:
        safe_send(bot, snap,
            f"❓ Hướng dẫn dùng lệnh pending:\n"
            f"{divider()}\n"
            f"{bot.prefix}pending user (u): Xem tin chờ người dùng\n"
            f"{bot.prefix}pending thread (t): Xem tin chờ nhóm\n"
            f"{bot.prefix}pending all (a): Xem tất cả\n"
            f"{bot.prefix}pending accept <số>: Duyệt (chấp nhận) các số\n"
            f"{bot.prefix}pending cancel <số>: Bỏ qua các số\n"
        )
        return

    if action in ["u", "user", "t", "thread", "a", "all", "al"]:
        safe_send(bot, snap, "⏳ Đang lấy danh sách tin nhắn chờ...")

        threads_other = get_pending_threads(bot, ["OTHER"])
        threads_pending = get_pending_threads(bot, ["PENDING"])
        all_threads = threads_other + threads_pending

        seen = set()
        unique_threads = []
        for t in all_threads:
            if t["threadID"] not in seen:
                seen.add(t["threadID"])
                unique_threads.append(t)

        if action in ["u", "user"]:
            filtered = [t for t in unique_threads if not t["isGroup"]]
            title = "người dùng"
        elif action in ["t", "thread"]:
            filtered = [t for t in unique_threads if t["isGroup"]]
            title = "nhóm"
        else:
            filtered = unique_threads
            title = "tất cả"

        if not filtered:
            safe_send(bot, snap, f"❎ Hiện tại không có {title} nào trong hàng chờ.")
            return

        PENDING_SESSIONS[sender_id] = filtered

        msg = ""
        for i, t in enumerate(filtered, 1):
            msg += f"{i}. {t['name']}\n{t['threadID']}\n\n"

        msg += f"📌 Dùng: {bot.prefix}pending accept <số thứ tự> để duyệt\n"
        msg += f"📌 Dùng: {bot.prefix}pending cancel <số thứ tự> để bỏ qua"

        safe_send(bot, snap, msg)
        return

    if action in ["accept", "duyet", "cancel", "c"]:
        if sender_id not in PENDING_SESSIONS or not PENDING_SESSIONS[sender_id]:
            safe_send(bot, snap, "⚠️ Bạn chưa có danh sách hàng chờ nào, hãy dùng /pending (user|thread|all) trước.")
            return

        indices_str = args[1:]
        if not indices_str:
            safe_send(bot, snap, "⚠️ Vui lòng nhập các số thứ tự cần xử lý.\nVí dụ: /pending accept 1 2")
            return

        pending_list = PENDING_SESSIONS[sender_id]
        targets = []
        invalid = []

        for idx_str in indices_str:
            if not idx_str.isdigit():
                continue
            idx = int(idx_str)
            if 1 <= idx <= len(pending_list):
                targets.append(pending_list[idx - 1])
            else:
                invalid.append(idx_str)

        if invalid:
            safe_send(bot, snap, f"⚠️ Các số không hợp lệ (bỏ qua): {', '.join(invalid)}")

        if not targets:
            safe_send(bot, snap, "❌ Không có lựa chọn hợp lệ nào.")
            return

        if action in ["cancel", "c"]:
            safe_send(bot, snap, f"✅ Đã hủy {len(targets)} mục khỏi phiên xử lý.")
            return

        from _messaging._send import api as SendEvent
        safe_send(bot, snap, f"⏳ Đang duyệt {len(targets)} mục...")

        success_count = 0
        for t in targets:
            try:

                type_chat = None if t["isGroup"] else "user"
                sender = SendEvent()
                res = sender.send(bot.dataFB, contentSend=".", threadID=t["threadID"], typeChat=type_chat)
                if res and res.get("success"):
                    success_count += 1
            except Exception:
                pass
            time.sleep(1)

        safe_send(bot, snap, f"✅ Đã duyệt thành công {success_count}/{len(targets)} mục.")
        return

    safe_send(bot, snap, f"❌ Không rõ hành động '{action}'. Dùng /pending để xem hướng dẫn.")

COMMANDS = {"pending": cmd_pending}

HELP_INFO = {
    "pending": {
        "desc": "Quản lý tin nhắn chờ của bot (chỉ dành cho owner).",
        "usage": (
            "{p}pending [user | thread | all]\n"
            "   {p}pending accept <1 2 3>\n"
            "   {p}pending cancel <1 2 3>"
        ),
        "example": "{p}pending user\n   {p}pending accept 1 2",
    }
}