
from __future__ import annotations

import time
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Callable, Any

from _modules._common import build_profile_link, get_thread_info, get_thread_members
from _core._utils import log

class ThreadMembershipEventHandler:

    def __init__(
        self,
        dataFB: dict,
        send_reply: Callable[[dict, str], None],
        sync_cooldown: float = 10.0,
        bot: Any = None,
    ):
        self.dataFB = dataFB
        self.send_reply = send_reply
        self.sync_cooldown = sync_cooldown
        self.bot = bot

        self._thread_member_cache: dict[str, set[str]] = {}
        self._thread_last_sync: dict[str, float] = {}

        self._lock = threading.Lock()
        self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="thread_membership_sync")

    def process_message_event(self, snap: dict) -> None:
        if snap.get("type") != "thread":
            return

        thread_id = str(snap.get("replyToID") or "").strip()
        if not thread_id:
            return

        now = time.time()
        with self._lock:
            last_sync = self._thread_last_sync.get(thread_id, 0.0)
            if now - last_sync < self.sync_cooldown:
                return
            self._thread_last_sync[thread_id] = now

        self._executor.submit(self._bg_sync_and_process, snap, thread_id)

    def _bg_sync_and_process(self, snap: dict, thread_id: str) -> None:
        try:
            current_members = set(get_thread_members(self.dataFB, thread_id))
        except Exception as exc:
            log("warn", f"[event] Không lấy được member list cho thread {thread_id}: {exc}")
            return

        if not current_members:
            return

        with self._lock:
            previous_members = self._thread_member_cache.get(thread_id)
            if previous_members is None:
                self._thread_member_cache[thread_id] = current_members
                return

            joined = current_members - previous_members
            left = previous_members - current_members
            if not joined and not left:
                return

            self._thread_member_cache[thread_id] = current_members

        self._send_membership_update(snap, thread_id, joined, left, current_members)

        if joined and self.bot:
            bot_uid = str(self.bot.dataFB.get("FacebookID", ""))
            if bot_uid in joined:
                self._executor.submit(
                    self._auto_set_bot_nickname, thread_id, bot_uid
                )

    def _send_membership_update(
        self,
        snap: dict,
        thread_id: str,
        joined: set[str],
        left: set[str],
        current_members: set[str],
    ) -> None:
        thread_info = get_thread_info(self.dataFB, thread_id) or {}
        total_members = thread_info.get("memberCount") or str(len(current_members))
        joinable_link = thread_info.get("urlJoinableThread") or "Không có"
        thread_name = thread_info.get("name") or "Không xác định"

        timestamp = snap.get("timestamp")
        event_time = (
            datetime.fromtimestamp(timestamp / 1000.0).strftime("%Y-%m-%d %H:%M:%S")
            if isinstance(timestamp, (int, float))
            else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )

        lines: list[str] = ["📌 Cập nhật thành viên nhóm:"]
        lines.append(f"- Thread: {thread_name}")
        lines.append(f"- Tổng thành viên hiện tại: {total_members}")
        lines.append(f"- Link mời nhóm: {joinable_link}")
        lines.append(f"- Thời gian: {event_time}")

        if joined:
            lines.append(f"- Mới vào: {len(joined)}")
            lines.extend(self._format_member_lines(joined))

        if left:
            lines.append(f"- Mới ra: {len(left)}")
            lines.extend(self._format_member_lines(left))

        message = "\n".join(lines)

        try:
            self.send_reply(snap, message)
            log("bot", f"Gửi thông báo thành viên thread {thread_id}: +{len(joined)} / -{len(left)}")
        except Exception as exc:
            log("err", f"[event] Không gửi được thông báo thành viên thread {thread_id}: {exc}")

    def _format_member_lines(self, member_ids: set[str]) -> list[str]:
        return [f"  • {member_id} ({build_profile_link(member_id)})" for member_id in sorted(member_ids)]

    def _auto_set_bot_nickname(self, thread_id: str, bot_uid: str) -> None:
        try:
            time.sleep(2.0)
            bot    = self.bot
            prefix = getattr(bot, "prefix", "/")
            name   = bot.config.get("botName", "Bot") if hasattr(bot, "config") else "Bot"
            nickname = f"[ {prefix} ] • {name}"

            from _features._thread._changeNickname import func as change_nickname_api
            res = change_nickname_api(self.dataFB, thread_id, bot_uid, nickname)
            if res.get("status") == "success":
                log("bot", f"[membership] Auto-rename bot -> '{nickname}' trong thread {thread_id}")
            else:
                log("warn", f"[membership] Auto-rename thất bại thread {thread_id}: {res.get('message')}")
        except Exception as exc:
            log("err", f"[membership] Lỗi auto-rename thread {thread_id}: {exc}")