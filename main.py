from __future__ import annotations

import json
import os
import random
import sys
import time
import threading
import traceback
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from _core._facebookLogin import loginFacebook
from _core._session import dataGetHome
from _core._utils import log
from _features._facebook import _search
from _messaging._send import api as SendAPI
from _messaging._unsend import func as unsend_message
from _messaging._listening import listeningEvent
from _modules import load_dynamic_modules
from _modules._common import is_admin
from _events import ThreadMembershipEventHandler

CONFIG_PATH = HERE / "config.json"
COOKIE_PATH = HERE / "cookie.json"
AUTOLOGIN_PATH = HERE / "autologin.json"

def load_config() -> dict:
    if not CONFIG_PATH.exists():
        template = {
            "botName": "Minato👽",
            "prefix": "/",
            "ownerID": ["61574596121645"],
            "version": "0.0.1",
            "youtube_cookiefile": ""
        }
        CONFIG_PATH.write_text(
            json.dumps(template, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        cfg = json.load(f)

    cookies_val = ""
    if COOKIE_PATH.exists():
        try:
            with COOKIE_PATH.open("r", encoding="utf-8") as f:
                cookie_data = json.load(f)
                cookies_val = cookie_data.get("cookies", "")
        except Exception:
            pass
    cfg["cookies"] = os.getenv("FBCHAT_COOKIE", "").strip() or cookies_val.strip()

    fb_email = ""
    fb_password = ""
    fb_2fa = ""
    save_cookies = True
    if not AUTOLOGIN_PATH.exists():
        template = {
            "fb_email": "",
            "fb_password": "",
            "fb_2fa": "",
            "save_cookies": True
        }
        AUTOLOGIN_PATH.write_text(
            json.dumps(template, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    else:
        try:
            with AUTOLOGIN_PATH.open("r", encoding="utf-8") as f:
                auto_data = json.load(f)
                fb_email = auto_data.get("fb_email", "")
                fb_password = auto_data.get("fb_password", "")
                fb_2fa = auto_data.get("fb_2fa", "")
                save_cookies = auto_data.get("save_cookies", True)
        except Exception:
            pass

    cfg["fb_email"] = os.getenv("FBCHAT_EMAIL", "").strip() or fb_email.strip()
    cfg["fb_password"] = os.getenv("FBCHAT_PASSWORD", "").strip() or fb_password.strip()
    cfg["fb_2fa"] = os.getenv("FBCHAT_2FA", "").strip() or fb_2fa.strip()
    cfg["youtube_cookiefile"] = os.getenv("YOUTUBE_COOKIEFILE", "").strip() or str(cfg.get("youtube_cookiefile", "")).strip()
    cfg["save_cookies"] = save_cookies

    cfg.setdefault("prefix", "/")
    cfg.setdefault("ownerID", [])
    cfg.setdefault("admins", [])
    return cfg

def save_cookie_file(cookies_str: str) -> None:
    try:
        with COOKIE_PATH.open("w", encoding="utf-8") as f:
            json.dump({"cookies": cookies_str}, f, indent=2, ensure_ascii=False)
    except Exception as exc:
        log("err", f"Không thể lưu cookie mới: {exc}")

def login_and_refresh_cookie(cfg: dict) -> str | None:
    email = cfg.get("fb_email")
    password = cfg.get("fb_password")
    if not email or not password:
        return None

    log("boot", "Đang lấy cookie Facebook mới...")
    login_result = loginFacebook(email, password, cfg.get("fb_2fa")).main()
    if login_result.get("success"):
        new_cookie = login_result["success"].get("setCookies")
        if new_cookie:
            cfg["cookies"] = new_cookie
            if cfg.get("save_cookies", True):
                save_cookie_file(new_cookie)
                log("boot", "Đã lưu cookie mới vào cookie.json.")
            return new_cookie
    error = login_result.get("error") or {}

    if error.get("error_subcode") == 1348162:
        log("warn", "Đăng nhập yêu cầu 2FA.")
    log("err", f"Đăng nhập mới thất bại: {error.get('title')} - {error.get('description')}")
    return None

def init_data_fb(cfg: dict) -> dict:
    if not cfg.get("cookies") and cfg.get("fb_email") and cfg.get("fb_password"):
        login_and_refresh_cookie(cfg)

    if not cfg.get("cookies"):
        return {}

    try:
        dataFB = dataGetHome(cfg["cookies"])

        if dataFB.get("checkpoint"):
            log("warn", "Session cookie checkpoint.")
            if cfg.get("fb_email") and cfg.get("fb_password"):
                if login_and_refresh_cookie(cfg):
                    dataFB = dataGetHome(cfg["cookies"])
                    if dataFB.get("FacebookID") and not dataFB.get("checkpoint"):
                        return dataFB
                log("err", "Checkpoint failed.")
                return {}

        if dataFB.get("FacebookID"):
            return dataFB
    except Exception as exc:
        log("err", f"Không thể khởi tạo session: {exc}")

    if cfg.get("fb_email") and cfg.get("fb_password"):
        if login_and_refresh_cookie(cfg):
            try:
                dataFB = dataGetHome(cfg["cookies"])
                if dataFB.get("FacebookID"):
                    return dataFB
            except Exception as exc:
                log("err", f"Lỗi login session: {exc}")

    return {}

class SimpleBot:

    def __init__(self, dataFB: dict, config: dict | None = None, prefix: str = "/", admins: list | None = None):
        self.dataFB = dataFB
        self.config = config or {}
        self.prefix = prefix
        self.admins = set(map(str, admins or []))

        self.sender = SendAPI()
        self.listener = listeningEvent(dataFB, config=self.config)

        try:
            from _core._utils import preload_name_cache
            preload_name_cache(self.dataFB, self.listener.fbt)
        except Exception:
            pass

        self._last_seen_message_id: str | None = None

        self._last_bot_message: dict[str, str] = {}

        self._cooldowns: dict[str, float] = {}

        self.thread_events = ThreadMembershipEventHandler(self.dataFB, self._reply)

        self._handlers = {}

        dynamic_cmds = load_dynamic_modules()
        for cmd_name, cmd_func in dynamic_cmds.items():
            self._handlers[cmd_name] = lambda snap, arg, func=cmd_func: func(self, snap, arg)

        try:
            import _modules._common as common_mod
            common_mod.BOT_START_TIME = time.time()
        except ImportError:
            pass

    def run(self) -> None:
        try:
            from _core._utils import check_and_download_fonts
            check_and_download_fonts()
        except Exception:
            pass
        log("bot", f"Đăng nhập với UID = {self.dataFB.get('FacebookID')}")
        self.listener.get_last_seq_id()

        t = threading.Thread(
            target=self.listener.connect_mqtt,
            name="fbchat-listener",
            daemon=True,
        )
        t.start()
        log("bot", "Listener đã khởi động. Nhấn Ctrl+C để thoát.")

        try:
            while True:
                self._poll_once()
                time.sleep(0.3)
        except KeyboardInterrupt:
            log("bot", "Đã dừng theo yêu cầu người dùng.")

    def _poll_once(self) -> None:
        snap = self.listener.bodyResults
        mid = snap.get("messageID")
        body = snap.get("body")

        if not mid or mid == self._last_seen_message_id:
            return
        self._last_seen_message_id = mid

        sender_id = str(snap.get("userID") or "")
        if sender_id == str(self.dataFB.get("FacebookID")):
            return

        if not body:
            self.thread_events.process_message_event(snap)
            return

        from _modules._common import get_sender_role
        from _core._utils import get_cached_name, resolve_name_async

        sender_role = get_sender_role(self, snap).upper()
        sender_name = get_cached_name(sender_id) or f"UID:{sender_id}"
        thread_id = str(snap.get("replyToID") or "").strip()

        resolve_name_async(self.dataFB, sender_id, is_thread=False)

        if snap.get("type") == "thread" and thread_id:
            thread_name = get_cached_name(thread_id) or f"ThreadID:{thread_id}"
            resolve_name_async(self.dataFB, thread_id, is_thread=True)
            source_info = f"Group: {thread_name}"
        else:
            source_info = "Private"

        log("recv", f"[{source_info}] | [{sender_role}] {sender_name} | Message: {body!r}")
        self.thread_events.process_message_event(snap)

        if not body.startswith(self.prefix):
            return

        without_prefix = body[len(self.prefix):].strip()
        if not without_prefix:
            return
        parts = without_prefix.split(maxsplit=1)
        cmd = parts[0].lower()
        arg = parts[1] if len(parts) > 1 else ""

        handler = self._handlers.get(cmd)
        if handler is None:
            return

        if cmd not in ("qtvonly", "only"):
            try:
                from _modules.qtvonly import is_qtv_only
                from _modules._common import is_thread_admin
                thread_id_str = str(snap.get("replyToID") or "")
                if is_qtv_only(thread_id_str):

                    allowed = is_admin(self, snap) or is_thread_admin(self, snap)
                    if not allowed:
                        log("warn", f"[qtvonly] Chặn lệnh '{cmd}' từ {sender_id} tại thread {thread_id_str}")
                        return
            except ImportError:
                pass

        now = time.time()
        last_time = self._cooldowns.get(sender_id, 0.0)
        cooldown_duration = 2.0
        if now - last_time < cooldown_duration:
            log("warn", f"Bỏ qua lệnh {self.prefix}{cmd} từ {sender_id} do quá nhanh (Rate limited).")
            return
        self._cooldowns[sender_id] = now

        delay = random.uniform(0.5, 1.5)
        time.sleep(delay)

        try:
            handler(snap, arg)
        except Exception as exc:
            log("err", f"Lỗi khi xử lý lệnh /{cmd}: {exc}")
            traceback.print_exc()

    def _reply(self, snap: dict, content: str, typeAttachment=None, attachmentID=None) -> None:
        thread_id = snap["replyToID"]
        type_chat = "user" if snap.get("type") == "user" else None

        result = self.sender.send(
            self.dataFB,
            content,
            thread_id,
            typeAttachment=typeAttachment,
            attachmentID=attachmentID,
            typeChat=type_chat,
            replyMessage=True,
            messageID=snap.get("messageID"),
        )

        if isinstance(result, dict) and result.get("success") == 1:
            try:
                self._last_bot_message[str(thread_id)] = (
                    result["payload"]["messageID"]
                )
            except (KeyError, TypeError):
                pass
            log("send", f"-> {thread_id}: {content!r} (AttachID: {attachmentID})")
        else:
            log("send", f"FAIL -> {thread_id}: {result}")

    def _send_photo(self, snap: dict, file_path: str, caption: str = "") -> None:
        from _messaging._attachments import func as upload_attachment
        try:
            log("bot", f"Đang upload ảnh lên Facebook: {file_path}...")
            upload_result = upload_attachment(file_path, self.dataFB)
            if upload_result and upload_result.get("attachmentID"):
                attach_id = upload_result["attachmentID"]
                log("bot", f"Upload thành công! AttachmentID: {attach_id}")
                self._reply(snap, caption, typeAttachment="image", attachmentID=attach_id)
            else:
                log("err", f"Không lấy được attachmentID: {upload_result}")
                self._reply(snap, caption)
        except Exception as e:
            log("err", f"Lỗi gửi ảnh: {e}")
            self._reply(snap, caption)
        finally:

            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                    log("bot", f"Đã dọn dẹp ảnh cache: {os.path.basename(file_path)}")
                except Exception as e:
                    log("err", f"Không thể xóa ảnh cache {file_path}: {e}")

def main() -> None:
    cfg = load_config()

    log("boot", "Đang khởi tạo dataFB từ cookie…")
    dataFB = init_data_fb(cfg)

    if not dataFB.get("FacebookID"):
        log("boot", "❌ Không lấy được FacebookID — cookie có thể đã hết hạn hoặc thông tin đăng nhập sai.")
        sys.exit(1)

    bot = SimpleBot(
        dataFB,
        config=cfg,
        prefix=cfg["prefix"],
        admins=cfg.get("admins", []),
    )
    bot.run()

if __name__ == "__main__":
    main()